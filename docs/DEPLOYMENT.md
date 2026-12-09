# Deploy to Fly.io with Cloudflare

The production container serves React, Django, and challenge media on one hostname. The Fly Volume mounted at `/data` inside the container stores SQLite and challenge files. The app runs on one always-on Machine in Toronto (`yyz`). Deploys restart that Machine and can briefly interrupt service.

## 1. Create the Fly app and volume

[Install the Fly CLI](https://docs.fly.io/flyctl/install), then run these commands from the repository root. Replace the example app name with a globally unique Fly app name and the hostname with your custom domain. If you use a different region, update `primary_region` in `fly.toml` and create the volume in that same region.

```bash
export FLY_APP_NAME='your-unique-bam-boo-app'
export BAM_BOO_HOSTNAME='app.example.com'

fly auth login
fly apps create "$FLY_APP_NAME"
fly volumes create bam_boo_data --app "$FLY_APP_NAME" --region yyz --size 3

printf 'DJANGO_SECRET_KEY=%s\nDJANGO_ALLOWED_HOSTS=%s\n' \
  "$(openssl rand -hex 48)" "$BAM_BOO_HOSTNAME" |
  fly secrets import --app "$FLY_APP_NAME" --stage
```

`DJANGO_ALLOWED_HOSTS` accepts comma-separated hostnames when serving more than one custom domain. Add each hostname to Fly and Cloudflare separately. The Fly-provided `<app>.fly.dev` hostname is allowed automatically.

## 2. Enable automatic deploys

Create an app-scoped token. Copy the full output, including the `FlyV1` prefix.

```bash
fly tokens create deploy --app "$FLY_APP_NAME" --expiry 2160h
```

In the GitHub repository, open **Settings → Secrets and variables → Actions** and add both values.

| Where | Name | Value |
| --- | --- | --- |
| Variables | `FLY_APP_NAME` | Your Fly app name |
| Secrets | `FLY_API_TOKEN` | The app-scoped token |

The token above expires after 90 days. Replace the GitHub secret before it expires. [Fly.io deploy tokens and GitHub Actions](https://docs.fly.io/launch/continuous-deployment-with-github-actions)

Merge the workflow into `main`. Every push to `main`, including a pull request merge, triggers **Deploy to Fly.io**. The same workflow can be run manually from **Actions** with `main` selected. Deploys run one at a time. If several pushes arrive during a deployment, GitHub keeps the latest pending run.

To deploy from your terminal, use the same command as the workflow.

```bash
fly deploy --app "$FLY_APP_NAME" --remote-only --ha=false
```

After the first deploy, check that one Machine is running, that the volume is attached, and that the health endpoint responds.

```bash
fly status --app "$FLY_APP_NAME"
fly checks list --app "$FLY_APP_NAME"
curl --fail --show-error "https://${FLY_APP_NAME}.fly.dev/api/health/"
```

## 3. Load production data

From your local terminal, connect to the deployed Machine as `www-data`, the same user that runs Django. This keeps SQLite and imported files writable by the web application. [Fly SSH console options](https://docs.fly.io/flyctl/cmd/fly_ssh_console)

```bash
fly ssh console --app "$FLY_APP_NAME" --user www-data --pty --command /bin/bash
```

In that shell, run the following on a fresh volume. This copies the bundled challenge packages, publishes their media, loads the ConceptNet vectors required for tone grading, and sets up the admin account.

```bash
cd /app/backend
cp -Rn /app/bundled-challenges/. /data/challenges/
python manage.py import_challenges
python manage.py validate_challenges
python manage.py load_vectors --file /data/numberbatch-en-19.08.txt.gz
python manage.py createsuperuser
```

### Seed title-only challenges

Run these commands in the Fly SSH shell as `www-data` on either a fresh or an existing deployment. On a fresh volume, first import and validate the playable packages using the commands above.

```bash
cd /app/backend
python manage.py seed_challenge_titles --dry-run
python manage.py seed_challenge_titles
```

The dry run previews which titles and dates will be added. Seeding uses the dates in `challenges/source_data/challenge_titles.json` and skips existing slugs, including playable challenges. New entries appear as **Coming soon** on the calendar until you publish their packages. Run `validate_challenges` before seeding, since it reports placeholders as incomplete until their packages are published. To publish a placeholder later, keep its existing name, slug, and date. Import its package with **Replace an existing challenge with this slug** in Django admin or `import_challenges <slug> --replace`. [Challenge title backlog](CHALLENGES.md#seed-the-title-backlog)

Use Django admin at `/admin/` to import or replace challenge ZIP packages. When a Git commit updates a bundled challenge, the new package is included in the image under `/app/bundled-challenges`. Publish it through the admin import to update the live content. Startup applies schema migrations to the mounted database. Data setup and content publishing are separate operations.

The volume contains `/data/db.sqlite3`, `/data/challenges/`, and `/data/media/`. Keep one Machine attached to this volume. Before significant migrations or content imports, back up the database and both directories together, and keep a copy outside the volume. Fly also provides [volume snapshots](https://docs.fly.io/volumes/snapshots/).

## 4. Connect the custom domain through Cloudflare

1. Add your domain to Cloudflare and wait for the zone to become active after updating the registrar's nameservers. [Cloudflare zone setup](https://developers.cloudflare.com/dns/zone-setups/full-setup/setup/)
2. Register your chosen hostname and display its DNS setup on Fly.

   ```bash
   fly certs add "$BAM_BOO_HOSTNAME" --app "$FLY_APP_NAME"
   fly certs setup "$BAM_BOO_HOSTNAME" --app "$FLY_APP_NAME"
   ```

3. In **Cloudflare → DNS → Records**, add the `_fly-ownership` TXT record with the exact name and value shown by Fly. For the subdomain, add an **AAAA** record using the public IPv6 address from Fly. If Fly shows a public IPv4 address, add an **A** record for the same name. For example, use `app` as the record name for `app.example.com` in the `example.com` zone. Start with **DNS only** while Fly issues the certificate, and keep the ownership TXT record in place for renewal. Fly also supports using its CNAME target as an alternative to the address records. [Fly.io custom domains](https://docs.fly.io/networking/custom-domain)
4. Wait for Fly's certificate to be ready and verify HTTPS directly.

   ```bash
   fly certs check "$BAM_BOO_HOSTNAME" --app "$FLY_APP_NAME"
   curl --fail --show-error "https://$BAM_BOO_HOSTNAME/api/health/"
   ```

5. When Fly's certificate and Cloudflare's edge certificate are both active, set Cloudflare **SSL/TLS** mode to **Full (strict)** and switch the subdomain's address records (or its CNAME) to **Proxied**. If the zone has custom cache rules, ensure `/api/*`, `/admin/*`, and `/media/*` bypass them. [Fly.io with Cloudflare](https://docs.fly.io/networking/understanding-cloudflare) · [Cloudflare Full (strict)](https://developers.cloudflare.com/ssl/origin-configuration/ssl-modes/full-strict/)
6. Open the custom domain, refresh `/login` directly, sign in, and play a challenge with audio. Check `/admin/` and repeat the health request through Cloudflare.

If a release fails, check the **Deploy to Fly.io** workflow log and run `fly logs --app "$FLY_APP_NAME"`. For TLS errors, use `fly certs check` and check the Cloudflare proxy and SSL settings.

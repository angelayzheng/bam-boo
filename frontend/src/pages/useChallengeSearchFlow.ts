import { useEffect, useMemo, useState } from 'react'
import type { ChallengeSearchFilters } from '../challengeCatalog/boundaries/dataAccessInterfaces'
import { challengeSearchApi } from '../challengeCatalog/dataAccessInterface/challengeSearchGatewayApi'
import { SearchChallengesInteractor } from '../challengeCatalog/useCases/searchChallenges/searchChallengesInteractor'
import { SearchChallengesPresenter } from '../challengeCatalog/useCases/searchChallenges/searchChallengesPresenter'
import {
  emptyChallengeSearchFilters,
  initialChallengeSearchViewModel,
} from '../challengeCatalog/viewModels/challengeSearchViewModel'

export function useChallengeSearchFlow() {
  const [filters, setFilters] = useState(emptyChallengeSearchFilters)
  const [request, setRequest] = useState({
    filters: emptyChallengeSearchFilters,
  })
  const [viewModel, setViewModel] = useState(initialChallengeSearchViewModel)
  const search = useMemo(
    () =>
      new SearchChallengesInteractor(
        challengeSearchApi,
        new SearchChallengesPresenter(setViewModel),
      ),
    [],
  )

  useEffect(() => {
    const controller = new AbortController()
    void search.execute({ filters: request.filters, signal: controller.signal })
    return () => controller.abort()
  }, [search, request])

  return {
    filters,
    viewModel,
    changeFilter: (key: keyof ChallengeSearchFilters, value: string) =>
      setFilters((current) => ({ ...current, [key]: value })),
    submit: () => setRequest({ filters }),
    clear: () => {
      setFilters(emptyChallengeSearchFilters)
      setRequest((current) =>
        Object.values(current.filters).some((value) => value.trim())
          ? { filters: emptyChallengeSearchFilters }
          : current,
      )
    },
    retry: () => setRequest({ filters: request.filters }),
  }
}

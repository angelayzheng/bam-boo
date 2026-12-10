from users.useCases.ports import AuthenticationGateway

from .InputData import SignUpInputData
from .OutputBoundary import SignUpOutputBoundary
from .OutputData import SignUpOutcome, SignUpOutputData


class SignUpInteractor:
    def __init__(
        self, *, authentication: AuthenticationGateway, presenter: SignUpOutputBoundary
    ):
        self._authentication = authentication
        self._presenter = presenter

    def execute(self, data: SignUpInputData) -> None:
        result = self._authentication.create_account(
            username=data.username,
            password=data.password,
            email=data.email,
            group_id=data.group_id,
        )
        if result.account is None:
            self._presenter.present(
                SignUpOutputData(SignUpOutcome.INVALID_INPUT, errors=result.errors)
            )
            return
        if not self._authentication.start_session(result.account):
            self._presenter.present(
                SignUpOutputData(
                    SignUpOutcome.SESSION_FAILED,
                    errors={
                        "detail": [
                            "Account created, but sign-in could not be completed. "
                            "Please sign in."
                        ]
                    },
                )
            )
            return
        self._presenter.present(
            SignUpOutputData(SignUpOutcome.CREATED, account=result.account)
        )

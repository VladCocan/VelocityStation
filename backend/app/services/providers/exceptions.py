class ProviderConfigurationError(ValueError):
    pass


class ProviderNotReadyError(RuntimeError):
    pass


class ProviderHttpError(RuntimeError):
    pass


class ProviderUnavailableError(RuntimeError):
    pass
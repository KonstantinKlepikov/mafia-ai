from loguru import logger


def lwrapper(context: str = ''):
    """
    Sync logger decorator
    """

    def decorator_func(func):
        def wrapper(*args, **kwargs):
            logger.info(f'Start {context} func {func.__name__}')
            try:
                return func(*args, **kwargs)
            except Exception as err:
                logger.info(
                    f'Error during {context} func {func.__name__}, error text: {err}'
                )
                raise
            finally:
                logger.info(f'Finished {context} func {func.__name__}')

        return wrapper

    return decorator_func


def alwrapper(context: str = ''):
    """
    Async logger decorator
    """

    def decorator_func(func):
        async def wrapper(*args, **kwargs):
            logger.info(f'Start {context} func {func.__name__}')
            try:
                return await func(*args, **kwargs)
            except Exception as err:
                logger.info(
                    f'Error during {context} func {func.__name__}, error text: {err}'
                )
                raise
            finally:
                logger.info(f'Finished {context} func {func.__name__}')

        return wrapper

    return decorator_func

import pytest

from quant import config as qc


@pytest.fixture(scope="session")
def cfg():
    return qc.load()

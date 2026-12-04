import pytest
from app.schemas import ItemData
from app.validation import validate_unique, validate_batch_ids
from app.security import hash_password, verify_password


def test_unique_valid(product):
    validate_unique([ItemData(**product), ItemData(**(product | {'sku':'SW-2','slug':'sw-2'}))])


@pytest.mark.parametrize('changes', [{'sku':'SW-2'}, {'slug':'sw-2'}])
def test_unique_invalid(product, changes):
    with pytest.raises(ValueError):
        validate_unique([ItemData(**product), ItemData(**(product | changes))])


@pytest.mark.parametrize('ids', [[1], list(range(1,101))])
def test_ids_valid(ids):
    validate_batch_ids(ids)


@pytest.mark.parametrize('ids', [[], [1,1], list(range(1,102))])
def test_ids_invalid(ids):
    with pytest.raises(ValueError):
        validate_batch_ids(ids)


def test_password_hashes_are_salted():
    a, b = hash_password('secret'), hash_password('secret')
    assert a != b and a.startswith('$argon2id$') and b.startswith('$argon2id$')
    assert verify_password('secret', a) and verify_password('secret', b)


def test_verify_password_invalid():
    assert not verify_password('incorrect', hash_password('secret'))
    assert not verify_password('secret', 'invalid')

import pytest
from sqlalchemy.exc import SQLAlchemyError
from app.main import app
from app.database import get_db
from app.security import hash_password, verify_password

A=('admin','test-password')


def test_password_hash():
    encoded=hash_password('test')
    assert encoded.startswith('$argon2id$') and verify_password('test',encoded)
    assert not verify_password('wrong',encoded)
    assert not verify_password('test','bad hash')


@pytest.mark.parametrize('auth', [None, ('admin','wrong'), ('unknown','test-password')])
def test_auth_required(client,auth):
    r=client.get('/items',auth=auth)
    assert r.status_code==401 and r.headers['www-authenticate']=='Basic'


def test_health(client):
    assert client.get('/health').json()=={'status':'ok'}
    class BadDB:
        def execute(self,*args):
            raise SQLAlchemyError('down')
    app.dependency_overrides[get_db]=lambda: BadDB()
    assert client.get('/health').status_code==503


def test_crud(client,product):
    r=client.post('/items',auth=A,json=product)
    assert r.status_code==201, r.text
    i=r.json()['id']
    assert client.get(f'/items/{i}',auth=A).json()['sku']==product['sku']
    assert client.get('/items',auth=A).json()[0]['id']==i
    assert client.put(f'/items/{i}',auth=A,json=product|{'stock':3}).json()['stock']==3
    assert client.delete(f'/items/{i}',auth=A).status_code==204
    for method in ['get','put','delete']:
        args={'json':product} if method=='put' else {}
        assert getattr(client,method)(f'/items/{i}',auth=A,**args).status_code==404


def test_conflict(client,product):
    first=client.post('/items',auth=A,json=product).json()
    assert client.post('/items',auth=A,json=product).status_code==409
    second=client.post('/items',auth=A,json=product|{'sku':'SW-2','slug':'sw-2'}).json()
    assert client.put(f"/items/{second['id']}",auth=A,json=product).status_code==409
    assert client.get(f"/items/{first['id']}",auth=A).status_code==200


@pytest.mark.parametrize('changes', [{'stock':-1},{'price_uah':'-1'},{'sku':''},{'slug':'Bad Slug'},{'price_uah':'1.001'},{'unexpected':1}])
def test_validation(client,product,changes):
    assert client.post('/items',auth=A,json=product|changes).status_code==422


def test_bulk(client,product):
    i=client.post('/items',auth=A,json=product).json()['id']
    p2=product|{'sku':'SW-2','slug':'sw-2'}
    j=client.post('/items',auth=A,json=p2).json()['id']
    data=[{'id':i,'item':product|{'stock':7}},{'id':j,'item':p2|{'stock':8}}]
    r=client.put('/items',auth=A,json=data)
    assert r.status_code==200 and [x['stock'] for x in r.json()]==[7,8]
    assert client.put('/items',auth=A,json=[]).status_code==422
    assert client.put('/items',auth=A,json=[data[0],data[0]]).status_code==422
    assert client.put('/items',auth=A,json=[data[0],{'id':j,'item':product}]).status_code==409
    assert client.put('/items',auth=A,json=[data[0],{'id':99999,'item':p2}]).status_code==404
    assert client.delete('/items',auth=A).status_code==400
    assert client.delete('/items?confirm=true',auth=A).status_code==204
    assert client.get('/items',auth=A).json()==[]


def test_index_authenticated(client):
    response = client.get('/', auth=A)
    assert response.status_code == 200
    assert response.json() == {'service': 'NetStore API', 'version': '1.0.0', 'user': 'admin'}


def test_index_requires_auth(client):
    response = client.get('/')
    assert response.status_code == 401
    assert response.headers['www-authenticate'] == 'Basic'

import getpass
import json
import os
from pathlib import Path
import requests


class APIClient:
    def __init__(self, base_url, username, password):
        self.base_url = base_url.rstrip('/')
        self.session = requests.Session()
        self.session.auth = (username, password)

    def request(self, method, path, **kwargs):
        response = self.session.request(method, self.base_url + path, timeout=15, **kwargs)
        if not response.ok:
            raise RuntimeError(f'{response.status_code}: {response.text}')
        return response.json() if response.content else None

    def list_items(self):
        return self.request('GET', '/items')

    def get_item(self, item_id):
        return self.request('GET', f'/items/{item_id}')

    def create_item(self, data):
        return self.request('POST', '/items', json=data)

    def update_item(self, item_id, data):
        return self.request('PUT', f'/items/{item_id}', json=data)

    def delete_item(self, item_id):
        return self.request('DELETE', f'/items/{item_id}')

    def bulk_update(self, data):
        return self.request('PUT', '/items', json=data)

    def clear(self):
        return self.request('DELETE', '/items', params={'confirm': 'true'})


def read_json():
    path = input('JSON file path (or enter JSON directly after @): ').strip()
    return json.loads(path[1:] if path.startswith('@') else Path(path).read_text(encoding='utf-8'))


def main():
    api = APIClient(os.getenv('API_URL', 'http://127.0.0.1:8000'), input('Username: '), getpass.getpass('Password: '))
    try:
        api.list_items()
    except (requests.RequestException, RuntimeError) as exc:
        print(exc)
        return
    while True:
        print('\n1 List | 2 Get | 3 Create | 4 Replace | 5 Delete | 6 Bulk replace | 7 Clear | 0 Exit')
        choice = input('> ').strip()
        try:
            if choice == '0':
                break
            if choice == '1':
                result = api.list_items()
                for p in result:
                    print(f"{p['id']:>4} {p['sku']:<22} {p['name']} | UAH: {p['price_uah']} | stock: {p['stock']}")
                continue
            if choice == '2': result = api.get_item(int(input('ID: ')))
            elif choice == '3': result = api.create_item(read_json())
            elif choice == '4': result = api.update_item(int(input('ID: ')), read_json())
            elif choice == '5': result = api.delete_item(int(input('ID: ')))
            elif choice == '6': result = api.bulk_update(read_json())
            elif choice == '7':
                if input('Type DELETE ALL to confirm: ') != 'DELETE ALL': continue
                result = api.clear()
            else: continue
            print(json.dumps(result, indent=2, ensure_ascii=False) if result is not None else 'OK (204)')
        except (ValueError, OSError, requests.RequestException, RuntimeError) as exc:
            print(f'Error: {exc}')
    api.session.close()


if __name__ == '__main__':
    main()

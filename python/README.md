# Python examples

Python 3.11 or later, [`huemn`](https://pypi.org/project/huemn/) 0.2.0. The SDK is async, so each script runs with `asyncio.run`.

```sh
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
export HUEMN_API_KEY="paste-your-key-here"
```

Use photos of yourself or of people who gave you permission. JPEG, PNG or WebP, up to 15 MiB.

| Command | Billed requests |
|---|---|
| `python detect.py PHOTO` | 1 |
| `python compare.py PHOTO_A PHOTO_B` (one face in each) | 1 |
| `python collection_search.py ENROLL_PHOTO SEARCH_PHOTO` | 2 (enroll, search) |
| `python errors.py ONE_FACE_PHOTO OTHER_PHOTO` (`OTHER_PHOTO`: no face or several) | 1 (the 401 and 422 calls are free) |

`collection_search.py` waits 30 seconds for indexing before its single search. Set `HUEMN_INDEXING_WAIT_SECONDS` to change that. It always deletes the collection it created and waits until the deletion operation completes.

Lint locally with `pip install ruff==0.17.6 && ruff check . && ruff format --check .` (configuration in [../ruff.toml](../ruff.toml)).

# wsgi-notes-api

A notes REST API as a plain WSGI app with SQLite, tags and tag filtering, using only the Python standard library. The app is tested by calling it directly, without a running server.

This is a practice project I wrote while learning. It is not production code and was not part of any job or team project.

## Run

```
python3 app.py # then: curl localhost:8000/notes
```

## Test

```
python3 -m unittest
```

"""gunicorn's settings in the container on the OVH server (Dockerfile CMD). PythonAnywhere does not use this.

Sized for memory: 2 workers x 2 threads within the 900 MB cap in config/deploy.yml. WEB_CONCURRENCY changes the
worker count without a rebuild.

No `preload_app`. The plagiarism check's segment-embedding matrix (api/segment_similarity.py, about 15,700 rows) is
loaded lazily, on a worker's first check, and reloaded when the corpus changes or after ten minutes, so preloading
before the fork would share nothing. Each worker holds its own copy, about 63 MB, and briefly a few times that while
it reloads (the rows and the matrix at once); the cap leaves room for both workers doing so together. The throttle counters are per
worker too (LocMemCache), so with 2 workers a per-IP rate can let through up to twice its limit.
"""

import os

bind = "0.0.0.0:8000"
workers = int(os.getenv("WEB_CONCURRENCY", "2"))
threads = int(os.getenv("GUNICORN_THREADS", "2"))
# Under kamal-proxy's response_timeout (60 s).
timeout = 60
# Matches Kamal's drain_timeout, so in-flight requests finish when an old container stops.
graceful_timeout = 30
# Recycle workers now and then, so a slow leak can't grow without bound.
max_requests = 1000
max_requests_jitter = 100
# Heartbeat files in memory, not on the container's overlay filesystem.
worker_tmp_dir = "/dev/shm"
accesslog = "-"
errorlog = "-"

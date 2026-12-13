"""Ograničenje prijava za jedan proces, sigurno pri radu više dretvi."""

from hashlib import sha256
from math import ceil
from threading import Lock
from time import monotonic


class LoginRateLimiter:
    def __init__(self, account_limit=10, ip_limit=30, window=60,
                 max_keys=4096, clock=monotonic):
        self.account_limit = account_limit
        self.ip_limit = ip_limit
        self.window = window
        self.max_keys = max_keys
        self.clock = clock
        self.lock = Lock()
        # None označava pokušaj koji još nije završen; vrijeme označava neuspjeh.
        self.buckets = {}

    def reserve(self, username, ip):
        # Fiksna duljina ključa; korisničko ime je osjetljivo na velika/mala slova
        # jednako kao u SQLite upitu za prijavu.
        account = ("account", sha256(username.encode("utf-8", errors="surrogatepass")).digest())
        address = ("ip", ip)
        keys = (account, address)
        with self.lock:
            now = self.clock()
            for key, bucket in list(self.buckets.items()):
                for attempt, finished in list(bucket.items()):
                    if finished is not None and now - finished >= self.window:
                        del bucket[attempt]
                if not bucket:
                    del self.buckets[key]

            retry = []
            for key, limit in zip(keys, (self.account_limit, self.ip_limit)):
                bucket = self.buckets.get(key, {})
                if len(bucket) >= limit:
                    finished = [t for t in bucket.values() if t is not None]
                    retry.append(max(1, ceil(min(finished) + self.window - now))
                                 if finished else 1)
            if retry:
                return None, max(retry)
            # Ne izbacujemo aktivne brojače jer bi to omogućilo zaobilaženje limita.
            if len(self.buckets) + sum(k not in self.buckets for k in keys) > self.max_keys:
                return None, self.window

            attempt = object()
            for key in keys:
                self.buckets.setdefault(key, {})[attempt] = None
            return (keys, attempt), 0

    def finish(self, reservation, success):
        keys, attempt = reservation
        with self.lock:
            now = self.clock()
            for key in keys:
                bucket = self.buckets[key]
                if success is True:
                    del bucket[attempt]
                    if key[0] == "account":
                        # Uspjeh briše neuspjehe računa, ali ne i aktivne rezervacije.
                        for previous, finished in list(bucket.items()):
                            if finished is not None:
                                del bucket[previous]
                elif success is False:
                    bucket[attempt] = now
                else:
                    # Interna pogreška nije pogrešna lozinka.
                    del bucket[attempt]
                if not bucket:
                    del self.buckets[key]

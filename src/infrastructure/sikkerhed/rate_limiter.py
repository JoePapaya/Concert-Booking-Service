import threading
import time
from collections import defaultdict, deque


class SlidingWindowRateLimiter:
    """Simpel sliding-window rate limiter til login (beskytter mod brute force, OWASP A07).

    Begrænsning: tilstanden ligger i processens hukommelse. Kører API'et i flere
    instanser (horisontal skalering), har hver instans sin egen tæller. I et rigtigt
    produktionsmiljø ville man flytte tællerne til en delt store (fx Redis) eller lade
    en API-gateway / Azure Front Door håndtere rate limiting.
    """

    def __init__(self, max_attempts: int, window_seconds: int):
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self._attempts: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def hit(self, key: str) -> bool:
        """Registrerer et forsøg. Returnerer False hvis grænsen er overskredet."""
        now = time.monotonic()
        with self._lock:
            attempts = self._attempts[key]
            while attempts and attempts[0] <= now - self.window_seconds:
                attempts.popleft()
            if len(attempts) >= self.max_attempts:
                return False
            attempts.append(now)
            return True

    def reset(self, key: str) -> None:
        with self._lock:
            self._attempts.pop(key, None)

# Algoritmer og kompleksitetsanalyse

De mest kritiske algoritmer i systemet handler om at undgå **konflikter**: et venue må ikke
huse to events på samme tid, og et event må ikke sælge flere billetter end kapaciteten.

## 1. Interval-overlap (venue-dobbeltbooking)

Et event optager tidsintervallet `[start, end)` på et venue. Intervallet er *halvåbent*: et
event der slutter kl. 22:00 overlapper **ikke** et event der starter kl. 22:00 (back-to-back er tilladt).

To intervaller `[a, b)` og `[c, d)` overlapper præcis når:

```
a < d  OG  c < b
```

Det er implementeret i `TimeSlot.overlaps` (`src/domain/value_objects.py`) og er **O(1)**.

Bevisskitse: intervallerne overlapper *ikke* hvis og kun hvis det ene ligger helt før det andet,
dvs. `b ≤ c` eller `d ≤ a`. Negationen (De Morgan) giver `b > c` og `d > a`.

### 1a. Ét nyt event mod n eksisterende: `find_overlapping` – O(n)

```python
def find_overlapping(candidate, existing):
    return [id for id, slot in existing if candidate.overlaps(slot)]
```

| | Kompleksitet |
|---|---|
| Tid | **O(n)** – hvert eksisterende interval sammenlignes én gang |
| Plads | **O(k)** – k = antal konflikter i resultatet |

Det er optimalt for et usorteret input: ethvert interval *kan* overlappe, så alle skal ses.

### 1b. I databasen: indekseret forespørgsel – O(log N + m)

I produktion læser vi ikke alle events ind i Python. `PostgresEventRepository.find_in_window`
lader databasen finde kandidaterne:

```sql
SELECT * FROM events
WHERE venue_id = :venue
  AND start_time < :new_end      -- eksisterende starter før det nye slutter
  AND end_time   > :new_start    -- og slutter efter det nye starter
  AND id <> :exclude_id;
```

med det sammensatte B-tree-indeks `ix_events_venue_start (venue_id, start_time)`.

- B-tree-opslaget på `venue_id = :venue` og range-scan på `start_time < :new_end` koster
  **O(log N + m)**, hvor N er alle events i tabellen og m er de events på venue'et, der starter
  før det nye event slutter.
- Uden indekset ville PostgreSQL lave en *sequential scan*: **O(N)** over hele tabellen.
- Testen `test_overlap_query_can_use_composite_index` verificerer med `EXPLAIN`, at planen bruger indekset.

> **Bemærk:** m kan i værste fald vokse med alle historiske events på venue'et. En yderligere
> optimering er et GiST-indeks på `tstzrange(start_time, end_time)`, der giver ægte
> interval-søgning i O(log N + k).

Domænefunktionen `find_overlapping` kører bagefter på de få kandidater fra databasen og
træffer den endelige afgørelse – så reglen er defineret ét sted (domænet), mens databasen
blot gør søgningen hurtig.

### 1c. Alle konflikter blandt n events: sweep line – O(n log n + k)

`find_all_conflicts` finder *alle* par af overlappende intervaller (fx til en rapport over
dobbeltbookinger eller ved import af mange events).

**Naiv løsning:** sammenlign alle par → n(n−1)/2 sammenligninger = **O(n²)**.

**Sweep line:**

```python
ordered = sorted(slots, key=start)  # O(n log n)
active = []  # min-heap over sluttider
for id, slot in ordered:
    while active and active[0].end <= slot.start:
        heappop(active)  # interval er slut - fjern
    conflicts += [(other, id) for other in active]  # alle aktive overlapper
    heappush(active, (slot.end, id))  # O(log n)
```

| Trin | Kompleksitet |
|---|---|
| Sortering | O(n log n) |
| Hvert interval pushes og poppes højst én gang | O(n log n) samlet |
| Rapportering af konflikter | O(k) |
| **I alt** | **O(n log n + k)** tid, **O(n)** plads |

k er antallet af konflikter i outputtet. Er der ingen eller få konflikter, er algoritmen
væsentligt hurtigere end O(n²). I værste fald (alle overlapper alle) er k = O(n²), og ingen
algoritme kan gøre det bedre, fordi outputtet selv har den størrelse (*output-sensitiv* algoritme).

**Korrekthed** er testet med en egenskabstest (`test_sweep_line_matches_naive_quadratic_algorithm`):
50 tilfældige sæt af 30 intervaller, hvor resultatet sammenlignes med den naive O(n²)-løsning.

## 2. Kapacitetstjek (oversalg)

| Operation | Kompleksitet | Hvorfor |
|---|---|---|
| `Event.available_tickets` | O(1) | `capacity - tickets_sold` – tælleren vedligeholdes ved hver reservation |
| `Event.reserve_tickets(q)` | O(1) | sammenligning + addition |

**Designvalg – tæller vs. optælling:** Alternativet ville være at beregne solgte billetter med
`SELECT SUM(quantity) FROM bookings WHERE event_id = ? AND status = 'confirmed'` ved hver booking.
Det koster O(b) for b bookinger på eventet (eller O(log B + b) med indeks). Den denormaliserede
tæller `tickets_sold` gør tjekket O(1), mod at tælleren skal holdes konsistent. Det sikres af:

1. **Unit of Work:** booking og tæller opdateres i samme transaktion.
2. **Rækkelås** (`SELECT ... FOR NO KEY UPDATE`): forhindrer *lost updates* ved samtidighed.
3. **CHECK constraint** `0 ≤ tickets_sold ≤ capacity` i databasen.

### Samtidighed: hvorfor låsen er nødvendig

Uden lås kan to transaktioner interleaves sådan:

| Tid | Transaktion A | Transaktion B |
|---|---|---|
| t1 | læser `tickets_sold = 2` (kapacitet 3) | |
| t2 | | læser `tickets_sold = 2` |
| t3 | 2 + 1 ≤ 3 ✔ → skriver 3 | |
| t4 | | 2 + 1 ≤ 3 ✔ → skriver 3 |

Resultat: 4 solgte billetter, men tælleren siger 3 (*lost update*). Med `FOR NO KEY UPDATE`
må B vente ved t2, til A har committet, og læser derefter 3 → `SoldOutError`.

**Målt:** `test_concurrent_bookings_never_oversell` lader 15 tråde købe samtidig til et event
med 3 billetter → præcis 3 lykkes. Fjernes låsen, fejler testen. Tilsvarende for venue-overlap:
8 arrangører opretter samtidig events i samme tidsrum → med lås lykkes 1, uden lås lykkedes alle 8.

Låsen er *finkornet* (én række pr. event): bookinger til forskellige events blokerer ikke hinanden.

## 3. Dobbeltbooking pr. bruger

`find_active(user_id, event_id)` bruger det partielle unikke indeks
`uq_bookings_active_user_event (user_id, event_id) WHERE status = 'confirmed'` → **O(log B)**.
Indekset er samtidig selve håndhævelsen af reglen i databasen.

## 4. Øvrige

| Operation | Kompleksitet | Bemærkning |
|---|---|---|
| Login (bcrypt) | O(2^cost) | *Bevidst* langsom: cost 12 ≈ 4096 iterationer ≈ 200 ms. Gør brute force dyrt. |
| JWT-validering | O(1) | HMAC-SHA256 over tokenet; intet databaseopslag for selve signaturen. |
| Rate limiter (sliding window) | O(1) amortiseret | deque pr. nøgle; gamle tidsstempler fjernes fra venstre. |
| Bookingnummer | O(1) | `secrets.token_hex(4)` – 2³² muligheder, ikke gætbart (modsat fortløbende id'er). |

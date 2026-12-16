# Həftə 3 — Ulduz sxemi və analitik SQL

Tələbə ID-si **M2026201217**, qrup **M656a**. Generator üçün **2026201217** istifadə edildi. Domen **kinoteatr**, filiallar isə **Binəqədi, Səbail, Xətai** oldu.

## Biznes prosesi və dənəvərlik

Tamaşaçı kinoteatr filialında seçdiyi film üçün bir və ya bir neçə bilet alır. Hadisə sətri satışın tarixini, satış filialını və bilet sayını saxlayır. Film kataloqda kateqoriya və vahid qiymətlə təyin olunur. Tamaşaçı sonradan profilindəki filialı və ya planı dəyişə bilər.

**Fakt dənəvərliyi** bir `event_id` üçün bir bilet satışı hadisəsidir. Bir hadisənin `quantity` dəyəri birdən böyük ola bilər. Hadisənin gəliri `quantity × unit_price` hesablanır.

## Ulduz sxemi və cədvəllər

Sxem dörd ölçünü bir fakt cədvəlinə bağlayır. `fact_event.event_branch` bileti satan filialdır. `dim_person.home_branch` tamaşaçının profilindəki filialdır və zamanla dəyişə bilər. Fakt `person_sk` ilə hadisənin tarixinə uyğun profil versiyasına bağlanır. Fakt yüklənəndə vahid qiymət ayrıca saxlanır.

Köçürmək üçün [sxem nümunəsi](schema-reference.png) və icra olunan [DDL](schema.sql).

Təqvim aralığı **01.01.2026 – 28.11.2026** oldu.

| Cədvəl | Sətir sayı |
| --- | --- |
| dim_branch | 3 |
| dim_date | 332 |
| dim_item | 300 |
| dim_person | 845 |
| fact_event | 25000 |

## SCD tip 2

CSV-də **57** dəyişiklik müşahidəsi, şəxs və tarix üzrə **56** fərqli müşahidə var. Eyni günə düşən müşahidələrdən fayldakı sonuncu seçildi. Filial və plan əvvəlki vəziyyətlə eyni qaldıqda yeni versiya açılmadı. **45** yeni versiya yarandı. `valid_from` dövrə daxildir, `valid_to` yeni dövrün başladığı gündür. Cari versiyada `valid_to` boşdur.

Ən çox faktiki dəyişiklikli tamaşaçı üçün bütün versiyalar aşağıdadır. Bərabər dəyişiklik sayında ən kiçik `person_id` seçildi. [SQL](queries/scd2_most_changed.sql)

| person_id | name | person_sk | home_branch | plan | valid_from | valid_to | actual_changes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 83 | tamaşaçı_83 | 83 | Binəqədi | premium | 2026-01-01 | 2026-09-01 | 1 |
| 83 | tamaşaçı_83 | 84 | Binəqədi | standart | 2026-09-01 | — | 1 |

## Analitik sorğular

### a. Filial üzrə aylıq hadisə sayı və gəlir

Hadisə sayı `count(*)`, gəlir isə bilet sayı ilə vahid qiymətin hasillərinin cəmidir. Nəticə **33** sətirdir. [SQL](queries/a_monthly_branch.sql)

| month_start | event_branch | event_count | revenue |
| --- | --- | --- | --- |
| 2026-01-01 | Binəqədi | 764 | 42612.85 |
| 2026-01-01 | Səbail | 756 | 41070.48 |
| 2026-01-01 | Xətai | 741 | 39167.56 |
| 2026-02-01 | Binəqədi | 720 | 39736.43 |
| 2026-02-01 | Səbail | 757 | 39015.77 |


### b. Hər ayın ən çox bilet satılan filmləri

Filmlər satılan bilet sayına görə sıralandı. `DENSE_RANK` eyni saylara eyni pilləni verir və növbəti pilləni atlamır. İlk **3** pillə seçildi. Bərabərlik olduqda bir ayda üçdən çox film görünə bilər. Nəticə **43** sətirdir. [SQL](queries/b_monthly_top_items.sql)

| month_start | item_id | title | tickets_sold | sales_rank |
| --- | --- | --- | --- | --- |
| 2026-01-01 | 151 | film_151 | 54 | 1 |
| 2026-01-01 | 67 | film_67 | 45 | 2 |
| 2026-01-01 | 171 | film_171 | 44 | 3 |
| 2026-02-01 | 117 | film_117 | 43 | 1 |
| 2026-02-01 | 204 | film_204 | 43 | 1 |


### c. Filial üzrə aylıq artım faizi

`LAG` eyni filialın əvvəlki ayındakı göstəricini gətirir. Əvvəlki ay boş və ya sıfır olduqda faiz boş göstərilir. Nəticə **33** sətirdir. [SQL](queries/c_monthly_growth.sql)

| month_start | branch_name | event_count | previous_events | event_growth_pct | revenue_growth_pct |
| --- | --- | --- | --- | --- | --- |
| 2026-01-01 | Binəqədi | 764 | — | — | — |
| 2026-01-01 | Səbail | 756 | — | — | — |
| 2026-01-01 | Xətai | 741 | — | — | — |
| 2026-02-01 | Binəqədi | 720 | 764 | -5.76 | -6.75 |
| 2026-02-01 | Səbail | 757 | 756 | 0.13 | -5.0 |


### d. Heç vaxt bileti satılmamış filmlər

`ANTI JOIN` fakt cədvəlində uyğun hadisəsi olmayan filmləri seçir. Nəticə **0** sətirdir. [SQL](queries/d_unused_items.sql)

Sorğu bu datasetdə boş nəticə qaytardı.


### e. SCD 2 və SCD 1 üzrə filial gəliri

Gəlir tamaşaçının hadisə tarixindəki profil filialına və onun cari profil filialına görə ayrıca hesablandı. Fərq `SCD 2 − SCD 1` formasındadır. Ümumi gəlir **1340691.98**, filial fərqlərinin cəmi **0.00** oldu. Nəticə **3** sətirdir. [SQL](queries/e_scd_revenue.sql)

| branch_name | scd2_revenue | scd1_revenue | difference |
| --- | --- | --- | --- |
| Binəqədi | 428633.46 | 430199.74 | -1566.28 |
| Səbail | 447558.19 | 450492.46 | -2934.27 |
| Xətai | 464500.33 | 459999.78 | 4500.55 |


### f. İndeksdən əvvəl və sonra icra planı

Hər sorğu əvvəlcə bir dəfə işlədi. İlkin müqayisə üçün nəticəni tam oxumaqla yeddi ayrı icranın medianı ölçüldü. Ən yavaş sorğu **e** oldu. Həmin sorğuda istifadə olunan sütuna aşağıdakı indeks yaradıldı.

| Sorğu | İndeksdən əvvəl median, ms |
| --- | --- |
| a | 3.604 |
| b | 5.368 |
| c | 5.715 |
| d | 2.700 |
| e | 5.941 |

```sql
CREATE INDEX ix_fact_event_person ON fact_event(person_sk);
```

Sorğunun medianı indeksdən əvvəl **5.941 ms**, sonra **4.244 ms** oldu. Sonrakı vaxtın ilkin vaxtdan fərqi **-1.697 ms** oldu. `Index Scan` ilkin planda **görünmür**, sonrakı planda **görünmür**. İndeksdən əvvəl və sonra sorğunun nəticələri sətir-sətir yoxlanıldı. Vaxtlar bu lokal icraya aiddir. İndeks planda istifadə edilməyəndə vaxt fərqini indeksin sürət qazancı kimi ölçmək olmur.

<details>
<summary>EXPLAIN ANALYZE — indeksdən əvvəl</summary>

```text
┌─────────────────────────────────────┐
│┌───────────────────────────────────┐│
││    Query Profiling Information    ││
│└───────────────────────────────────┘│
└─────────────────────────────────────┘
EXPLAIN ANALYZE WITH historical AS (     SELECT p.home_branch AS branch_name, sum(f.quantity * f.unit_price) AS revenue     FROM fact_event AS f     JOIN dim_person AS p USING (person_sk)     GROUP BY p.home_branch ), current_assignment AS (     SELECT current_person.home_branch AS branch_name,            sum(f.quantity * f.unit_price) AS revenue     FROM fact_event AS f     JOIN dim_person AS historical_person USING (person_sk)     JOIN dim_person AS current_person       ON current_person.person_id = historical_person.person_id      AND current_person.valid_to IS NULL     GROUP BY current_person.home_branch ) SELECT b.branch_name, coalesce(h.revenue, 0) AS scd2_revenue,        coalesce(c.revenue, 0) AS scd1_revenue,        coalesce(h.revenue, 0) - coalesce(c.revenue, 0) AS difference FROM dim_branch AS b LEFT JOIN historical AS h USING (branch_name) LEFT JOIN current_assignment AS c USING (branch_name) ORDER BY b.branch_name
┌────────────────────────────────────────────────┐
│┌──────────────────────────────────────────────┐│
││              Total Time: 0.0106s             ││
│└──────────────────────────────────────────────┘│
└────────────────────────────────────────────────┘
┌───────────────────────────┐
│           QUERY           │
└─────────────┬─────────────┘
┌─────────────┴─────────────┐
│      EXPLAIN_ANALYZE      │
│    ────────────────────   │
│           0 rows          │
│          (0.00s)          │
└─────────────┬─────────────┘
┌─────────────┴─────────────┐
│          ORDER_BY         │
│    ────────────────────   │
│     b.branch_name ASC     │
│                           │
│           3 rows          │
│          (0.00s)          │
└─────────────┬─────────────┘
┌─────────────┴─────────────┐
│         PROJECTION        │
│    ────────────────────   │
│        branch_name        │
│        scd2_revenue       │
│        scd1_revenue       │
│         difference        │
│                           │
│           3 rows          │
│          (0.00s)          │
└─────────────┬─────────────┘
┌─────────────┴─────────────┐
│         PROJECTION        │
│    ────────────────────   │
│        branch_name        │
│        scd2_revenue       │
│        scd1_revenue       │
│                           │
│           3 rows          │
│          (0.00s)          │
└─────────────┬─────────────┘
┌─────────────┴─────────────┐
│         HASH_JOIN         │
│    ────────────────────   │
│      Join Type: LEFT      │
│                           │
│        Conditions:        ├────────────────────────────────────────────────────────────────────────┐
│ branch_name = branch_name │                                                                        │
│                           │                                                                        │
│           3 rows          │                                                                        │
│          (0.00s)          │                                                                        │
└─────────────┬─────────────┘                                                                        │
┌─────────────┴─────────────┐                                                          ┌─────────────┴─────────────┐
│         HASH_JOIN         │                                                          │       HASH_GROUP_BY       │
│    ────────────────────   │                                                          │    ────────────────────   │
│      Join Type: LEFT      │                                                          │         Groups: #0        │
│                           │                                                          │    Aggregates: sum(#1)    │
│        Conditions:        ├──────────────┐                                           │                           │
│ branch_name = branch_name │              │                                           │                           │
│                           │              │                                           │                           │
│           3 rows          │              │                                           │           3 rows          │
│          (0.00s)          │              │                                           │          (0.00s)          │
└─────────────┬─────────────┘              │                                           └─────────────┬─────────────┘
┌─────────────┴─────────────┐┌─────────────┴─────────────┐                             ┌─────────────┴─────────────┐
│         TABLE_SCAN        ││       HASH_GROUP_BY       │                             │         PROJECTION        │
│    ────────────────────   ││    ────────────────────   │                             │    ────────────────────   │
│     Table: dim_branch     ││         Groups: #0        │                             │        home_branch        │
│   Type: Sequential Scan   ││    Aggregates: sum(#1)    │                             │ (CAST(quantity AS DECIMAL │
│                           ││                           │                             │   (18,0)) * unit_price)   │
│        Projections:       ││                           │                             │                           │
│        branch_name        ││                           │                             │                           │
│                           ││                           │                             │                           │
│           3 rows          ││           3 rows          │                             │        25,000 rows        │
│          (0.00s)          ││          (0.00s)          │                             │          (0.00s)          │
└───────────────────────────┘└─────────────┬─────────────┘                             └─────────────┬─────────────┘
                             ┌─────────────┴─────────────┐                             ┌─────────────┴─────────────┐
                             │         PROJECTION        │                             │         HASH_JOIN         │
                             │    ────────────────────   │                             │    ────────────────────   │
                             │        home_branch        │                             │      Join Type: INNER     │
                             │ (CAST(quantity AS DECIMAL │                             │                           │
                             │   (18,0)) * unit_price)   │                             │        Conditions:        ├───────────────────────────────────────────┐
                             │                           │                             │   person_sk = person_sk   │                                           │
                             │                           │                             │                           │                                           │
                             │        25,000 rows        │                             │        25,000 rows        │                                           │
                             │          (0.00s)          │                             │          (0.00s)          │                                           │
                             └─────────────┬─────────────┘                             └─────────────┬─────────────┘                                           │
                             ┌─────────────┴─────────────┐                             ┌─────────────┴─────────────┐                             ┌─────────────┴─────────────┐
                             │         HASH_JOIN         │                             │         HASH_JOIN         │                             │         TABLE_SCAN        │
                             │    ────────────────────   │                             │    ────────────────────   │                             │    ────────────────────   │
                             │      Join Type: INNER     │                             │      Join Type: INNER     │                             │     Table: fact_event     │
                             │                           │                             │                           │                             │   Type: Sequential Scan   │
                             │        Conditions:        │                             │        Conditions:        │                             │                           │
                             │   person_sk = person_sk   │                             │   person_id = person_id   │                             │        Projections:       │
                             │                           ├──────────────┐              │                           ├──────────────┐              │         person_sk         │
                             │                           │              │              │                           │              │              │          quantity         │
                             │                           │              │              │                           │              │              │         unit_price        │
                             │                           │              │              │                           │              │              │                           │
                             │        25,000 rows        │              │              │          845 rows         │              │              │        25,000 rows        │
                             │          (0.00s)          │              │              │          (0.00s)          │              │              │          (0.00s)          │
                             └─────────────┬─────────────┘              │              └─────────────┬─────────────┘              │              └───────────────────────────┘
                             ┌─────────────┴─────────────┐┌─────────────┴─────────────┐┌─────────────┴─────────────┐┌─────────────┴─────────────┐
                             │         TABLE_SCAN        ││         TABLE_SCAN        ││         TABLE_SCAN        ││         TABLE_SCAN        │
                             │    ────────────────────   ││    ────────────────────   ││    ────────────────────   ││    ────────────────────   │
                             │     Table: fact_event     ││     Table: dim_person     ││     Table: dim_person     ││     Table: dim_person     │
                             │   Type: Sequential Scan   ││   Type: Sequential Scan   ││   Type: Sequential Scan   ││   Type: Sequential Scan   │
                             │                           ││                           ││                           ││                           │
                             │        Projections:       ││        Projections:       ││        Projections:       ││        Projections:       │
                             │         person_sk         ││         person_sk         ││         person_sk         ││         person_id         │
                             │          quantity         ││        home_branch        ││         person_id         ││        home_branch        │
                             │         unit_price        ││                           ││                           ││                           │
                             │                           ││                           ││                           ││          Filters:         │
                             │                           ││                           ││                           ││     (valid_to IS NULL)    │
                             │                           ││                           ││                           ││                           │
                             │        25,000 rows        ││          845 rows         ││          845 rows         ││          800 rows         │
                             │          (0.00s)          ││          (0.00s)          ││          (0.00s)          ││          (0.00s)          │
                             └───────────────────────────┘└───────────────────────────┘└───────────────────────────┘└───────────────────────────┘
```

</details>

<details>
<summary>EXPLAIN ANALYZE — indeksdən sonra</summary>

```text
┌─────────────────────────────────────┐
│┌───────────────────────────────────┐│
││    Query Profiling Information    ││
│└───────────────────────────────────┘│
└─────────────────────────────────────┘
EXPLAIN ANALYZE WITH historical AS (     SELECT p.home_branch AS branch_name, sum(f.quantity * f.unit_price) AS revenue     FROM fact_event AS f     JOIN dim_person AS p USING (person_sk)     GROUP BY p.home_branch ), current_assignment AS (     SELECT current_person.home_branch AS branch_name,            sum(f.quantity * f.unit_price) AS revenue     FROM fact_event AS f     JOIN dim_person AS historical_person USING (person_sk)     JOIN dim_person AS current_person       ON current_person.person_id = historical_person.person_id      AND current_person.valid_to IS NULL     GROUP BY current_person.home_branch ) SELECT b.branch_name, coalesce(h.revenue, 0) AS scd2_revenue,        coalesce(c.revenue, 0) AS scd1_revenue,        coalesce(h.revenue, 0) - coalesce(c.revenue, 0) AS difference FROM dim_branch AS b LEFT JOIN historical AS h USING (branch_name) LEFT JOIN current_assignment AS c USING (branch_name) ORDER BY b.branch_name
┌────────────────────────────────────────────────┐
│┌──────────────────────────────────────────────┐│
││              Total Time: 0.0061s             ││
│└──────────────────────────────────────────────┘│
└────────────────────────────────────────────────┘
┌───────────────────────────┐
│           QUERY           │
└─────────────┬─────────────┘
┌─────────────┴─────────────┐
│      EXPLAIN_ANALYZE      │
│    ────────────────────   │
│           0 rows          │
│          (0.00s)          │
└─────────────┬─────────────┘
┌─────────────┴─────────────┐
│          ORDER_BY         │
│    ────────────────────   │
│     b.branch_name ASC     │
│                           │
│           3 rows          │
│          (0.00s)          │
└─────────────┬─────────────┘
┌─────────────┴─────────────┐
│         PROJECTION        │
│    ────────────────────   │
│        branch_name        │
│        scd2_revenue       │
│        scd1_revenue       │
│         difference        │
│                           │
│           3 rows          │
│          (0.00s)          │
└─────────────┬─────────────┘
┌─────────────┴─────────────┐
│         PROJECTION        │
│    ────────────────────   │
│        branch_name        │
│        scd2_revenue       │
│        scd1_revenue       │
│                           │
│           3 rows          │
│          (0.00s)          │
└─────────────┬─────────────┘
┌─────────────┴─────────────┐
│         HASH_JOIN         │
│    ────────────────────   │
│      Join Type: LEFT      │
│                           │
│        Conditions:        ├────────────────────────────────────────────────────────────────────────┐
│ branch_name = branch_name │                                                                        │
│                           │                                                                        │
│           3 rows          │                                                                        │
│          (0.00s)          │                                                                        │
└─────────────┬─────────────┘                                                                        │
┌─────────────┴─────────────┐                                                          ┌─────────────┴─────────────┐
│         HASH_JOIN         │                                                          │       HASH_GROUP_BY       │
│    ────────────────────   │                                                          │    ────────────────────   │
│      Join Type: LEFT      │                                                          │         Groups: #0        │
│                           │                                                          │    Aggregates: sum(#1)    │
│        Conditions:        ├──────────────┐                                           │                           │
│ branch_name = branch_name │              │                                           │                           │
│                           │              │                                           │                           │
│           3 rows          │              │                                           │           3 rows          │
│          (0.00s)          │              │                                           │          (0.00s)          │
└─────────────┬─────────────┘              │                                           └─────────────┬─────────────┘
┌─────────────┴─────────────┐┌─────────────┴─────────────┐                             ┌─────────────┴─────────────┐
│         TABLE_SCAN        ││       HASH_GROUP_BY       │                             │         PROJECTION        │
│    ────────────────────   ││    ────────────────────   │                             │    ────────────────────   │
│     Table: dim_branch     ││         Groups: #0        │                             │        home_branch        │
│   Type: Sequential Scan   ││    Aggregates: sum(#1)    │                             │ (CAST(quantity AS DECIMAL │
│                           ││                           │                             │   (18,0)) * unit_price)   │
│        Projections:       ││                           │                             │                           │
│        branch_name        ││                           │                             │                           │
│                           ││                           │                             │                           │
│           3 rows          ││           3 rows          │                             │        25,000 rows        │
│          (0.00s)          ││          (0.00s)          │                             │          (0.00s)          │
└───────────────────────────┘└─────────────┬─────────────┘                             └─────────────┬─────────────┘
                             ┌─────────────┴─────────────┐                             ┌─────────────┴─────────────┐
                             │         PROJECTION        │                             │         HASH_JOIN         │
                             │    ────────────────────   │                             │    ────────────────────   │
                             │        home_branch        │                             │      Join Type: INNER     │
                             │ (CAST(quantity AS DECIMAL │                             │                           │
                             │   (18,0)) * unit_price)   │                             │        Conditions:        ├───────────────────────────────────────────┐
                             │                           │                             │   person_sk = person_sk   │                                           │
                             │                           │                             │                           │                                           │
                             │        25,000 rows        │                             │        25,000 rows        │                                           │
                             │          (0.00s)          │                             │          (0.00s)          │                                           │
                             └─────────────┬─────────────┘                             └─────────────┬─────────────┘                                           │
                             ┌─────────────┴─────────────┐                             ┌─────────────┴─────────────┐                             ┌─────────────┴─────────────┐
                             │         HASH_JOIN         │                             │         HASH_JOIN         │                             │         TABLE_SCAN        │
                             │    ────────────────────   │                             │    ────────────────────   │                             │    ────────────────────   │
                             │      Join Type: INNER     │                             │      Join Type: INNER     │                             │     Table: fact_event     │
                             │                           │                             │                           │                             │   Type: Sequential Scan   │
                             │        Conditions:        │                             │        Conditions:        │                             │                           │
                             │   person_sk = person_sk   │                             │   person_id = person_id   │                             │        Projections:       │
                             │                           ├──────────────┐              │                           ├──────────────┐              │         person_sk         │
                             │                           │              │              │                           │              │              │          quantity         │
                             │                           │              │              │                           │              │              │         unit_price        │
                             │                           │              │              │                           │              │              │                           │
                             │        25,000 rows        │              │              │          845 rows         │              │              │        25,000 rows        │
                             │          (0.00s)          │              │              │          (0.00s)          │              │              │          (0.00s)          │
                             └─────────────┬─────────────┘              │              └─────────────┬─────────────┘              │              └───────────────────────────┘
                             ┌─────────────┴─────────────┐┌─────────────┴─────────────┐┌─────────────┴─────────────┐┌─────────────┴─────────────┐
                             │         TABLE_SCAN        ││         TABLE_SCAN        ││         TABLE_SCAN        ││         TABLE_SCAN        │
                             │    ────────────────────   ││    ────────────────────   ││    ────────────────────   ││    ────────────────────   │
                             │     Table: fact_event     ││     Table: dim_person     ││     Table: dim_person     ││     Table: dim_person     │
                             │   Type: Sequential Scan   ││   Type: Sequential Scan   ││   Type: Sequential Scan   ││   Type: Sequential Scan   │
                             │                           ││                           ││                           ││                           │
                             │        Projections:       ││        Projections:       ││        Projections:       ││        Projections:       │
                             │         person_sk         ││         person_sk         ││         person_sk         ││         person_id         │
                             │          quantity         ││        home_branch        ││         person_id         ││        home_branch        │
                             │         unit_price        ││                           ││                           ││                           │
                             │                           ││                           ││                           ││          Filters:         │
                             │                           ││                           ││                           ││     (valid_to IS NULL)    │
                             │                           ││                           ││                           ││                           │
                             │        25,000 rows        ││          845 rows         ││          845 rows         ││          800 rows         │
                             │          (0.00s)          ││          (0.00s)          ││          (0.00s)          ││          (0.00s)          │
                             └───────────────────────────┘└───────────────────────────┘└───────────────────────────┘└───────────────────────────┘
```

</details>

## Parametrli filial axtarışı

Filial adı və sətir sayı `:branch_name` və `:row_limit` vasitəsilə SQLAlchemy-yə dəyər kimi ötürülür. **Binəqədi** üçün ilk **5** nəticə qaytarıldı. Eyni ada bir apostrof əlavə ediləndə **0** sətir qaytarıldı və sorğu uğurla tamamlandı. [SQL](queries/branch_lookup.sql)

## Sınanan üsullar

- DuckDB-də `range()` vasitəsilə təqvimin **332** gününü bir `INSERT … SELECT` ilə yüklədim. Son tarixin də təqvimə düşməsi üçün yuxarı sərhədə bir gün əlavə olundu.
- `QUALIFY` aylıq reytinqi hesablandıqdan sonra süzgəcdən keçirdi və ilk **3** pillə üçün **43** sətir saxladı.

## İcra və müdafiə

```bash
python -m pip install -r requirements.txt
python gen_w3.py 2026201217
python run.py M2026201217 --report
python run.py M2026201217 --top 2
```

Son əmr **b** sorğusunu ilk iki reytinq pilləsi üçün işlədir. Nəticə sətrlərinin sayı çıxışda göstərilir. Müdafiədə `queries/b_monthly_top_items.sql` faylında `DENSE_RANK` funksiyasını `RANK` ilə əvəz edib bərabər satışların növbəti pilləyə təsirini göstərmək də mümkündür.

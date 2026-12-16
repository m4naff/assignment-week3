"""Sorğu nəticələrini terminalda və Markdown hesabatında göstər."""

from decimal import Decimal
from pathlib import Path


TITLES = {
    'a': 'Filial üzrə aylıq hadisə sayı və gəlir',
    'b': 'Hər ayın ən çox bilet satılan filmləri',
    'c': 'Filial üzrə aylıq artım faizi',
    'd': 'Heç vaxt bileti satılmamış filmlər',
    'e': 'SCD 2 və SCD 1 üzrə filial gəliri',
}


def display(value):
    if value is None:
        return '—'
    if isinstance(value, Decimal):
        return f'{value:.2f}'
    return str(value)


def table(columns, rows):
    rendered = [columns, ['---'] * len(columns), *rows]
    return '\n'.join('| ' + ' | '.join(map(display, row)) + ' |' for row in rendered)


def print_results(student_id, domain, branches, counts, source_counts, versions, results, lookup, top):
    print(f'Tələbə ID: {student_id}')
    print(f'Domen: {domain}. Filiallar: {", ".join(branches)}')
    print('Cədvəl sətirləri')
    for name, count in counts.items():
        print(f'  {name:<12} {count:>6}')
    print(f'SCD 2: {source_counts[0]} müşahidə, {source_counts[2]} yeni versiya.')
    for version in versions[1]:
        print(f'  {version[1]} | {version[3]} | {version[4]} | '
              f'{version[5]} → {display(version[6])}')
    for name, (_, rows) in results.items():
        print(f'{name}) {len(rows)} nəticə sətri', end='')
        if name == 'b':
            print(f' | ilk {top} reytinq pilləsi', end='')
        print()
        for row in rows[: (3 if name == 'e' else 1)]:
            print('  ' + ' | '.join(map(display, row)))
    print(f'Parametrli axtarış {lookup[0]!r}: {len(lookup[1])} sətir.')
    print(f'Apostroflu giriş: {len(lookup[2])} sətir.')


def write_report(student_id, sid, domain, branches, first_date, last_date, counts, source_counts,
                 versions, results, query_files, lookup, top, index_result):
    source_changes, distinct_days, new_versions = source_counts
    timings, slowest, index_sql, after_median, before_plan, after_plan = index_result
    date_text = f'{first_date:%d.%m.%Y} – {last_date:%d.%m.%Y}'
    counts_table = table(('Cədvəl', 'Sətir sayı'), list(counts.items()))
    total_revenue = sum(row[1] for row in results['e'][1])
    total_difference = sum(row[3] for row in results['e'][1])
    before_scan = 'var' if 'Index Scan' in before_plan else 'görünmür'
    after_scan = 'var' if 'Index Scan' in after_plan else 'görünmür'
    change = after_median - timings[slowest]
    timing_table = table(('Sorğu', 'İndeksdən əvvəl median, ms'),
                         [(name, f'{duration:.3f}') for name, duration in timings.items()])
    output = [f'''# Həftə 3 — Ulduz sxemi və analitik SQL

Tələbə ID-si **{student_id}**, qrup **M656a**. Generator üçün **{sid}** istifadə edildi. Domen **{domain}**, filiallar isə **{', '.join(branches)}** oldu.

## Biznes prosesi və dənəvərlik

Tamaşaçı kinoteatr filialında seçdiyi film üçün bir və ya bir neçə bilet alır. Hadisə sətri satışın tarixini, satış filialını və bilet sayını saxlayır. Film kataloqda kateqoriya və vahid qiymətlə təyin olunur. Tamaşaçı sonradan profilindəki filialı və ya planı dəyişə bilər.

**Fakt dənəvərliyi** bir `event_id` üçün bir bilet satışı hadisəsidir. Bir hadisənin `quantity` dəyəri birdən böyük ola bilər. Hadisənin gəliri `quantity × unit_price` hesablanır.

## Ulduz sxemi və cədvəllər

Sxem dörd ölçünü bir fakt cədvəlinə bağlayır. `fact_event.event_branch` bileti satan filialdır. `dim_person.home_branch` tamaşaçının profilindəki filialdır və zamanla dəyişə bilər. Fakt `person_sk` ilə hadisənin tarixinə uyğun profil versiyasına bağlanır. Fakt yüklənəndə vahid qiymət ayrıca saxlanır.

Köçürmək üçün [sxem nümunəsi](schema-reference.png) və icra olunan [DDL](schema.sql).

Təqvim aralığı **{date_text}** oldu.

{counts_table}

## SCD tip 2

CSV-də **{source_changes}** dəyişiklik müşahidəsi, şəxs və tarix üzrə **{distinct_days}** fərqli müşahidə var. Eyni günə düşən müşahidələrdən fayldakı sonuncu seçildi. Filial və plan əvvəlki vəziyyətlə eyni qaldıqda yeni versiya açılmadı. **{new_versions}** yeni versiya yarandı. `valid_from` dövrə daxildir, `valid_to` yeni dövrün başladığı gündür. Cari versiyada `valid_to` boşdur.

Ən çox faktiki dəyişiklikli tamaşaçı üçün bütün versiyalar aşağıdadır. Bərabər dəyişiklik sayında ən kiçik `person_id` seçildi. [SQL](queries/scd2_most_changed.sql)

{table(*versions)}

## Analitik sorğular
''']
    notes = {
        'a': 'Hadisə sayı `count(*)`, gəlir isə bilet sayı ilə vahid qiymətin hasillərinin cəmidir.',
        'b': f'Filmlər satılan bilet sayına görə sıralandı. `DENSE_RANK` eyni saylara eyni pilləni verir və növbəti pilləni atlamır. İlk **{top}** pillə seçildi. Bərabərlik olduqda bir ayda üçdən çox film görünə bilər.',
        'c': '`LAG` eyni filialın əvvəlki ayındakı göstəricini gətirir. Əvvəlki ay boş və ya sıfır olduqda faiz boş göstərilir.',
        'd': '`ANTI JOIN` fakt cədvəlində uyğun hadisəsi olmayan filmləri seçir.',
        'e': f'Gəlir tamaşaçının hadisə tarixindəki profil filialına və onun cari profil filialına görə ayrıca hesablandı. Fərq `SCD 2 − SCD 1` formasındadır. Ümumi gəlir **{total_revenue:.2f}**, filial fərqlərinin cəmi **{total_difference:.2f}** oldu.',
    }
    for name, (columns, rows) in results.items():
        output.append(f'### {name}. {TITLES[name]}\n\n{notes[name]} '
                      f'Nəticə **{len(rows)}** sətirdir. [SQL]({query_files[name]})\n')
        output.append(table(columns, rows[:5]) if rows else 'Sorğu bu datasetdə boş nəticə qaytardı.')
        output.append('\n')

    output.append(f'''### f. İndeksdən əvvəl və sonra icra planı

Hər sorğu əvvəlcə bir dəfə işlədi. İlkin müqayisə üçün nəticəni tam oxumaqla yeddi ayrı icranın medianı ölçüldü. Ən yavaş sorğu **{slowest}** oldu. Həmin sorğuda istifadə olunan sütuna aşağıdakı indeks yaradıldı.

{timing_table}

```sql
{index_sql};
```

Sorğunun medianı indeksdən əvvəl **{timings[slowest]:.3f} ms**, sonra **{after_median:.3f} ms** oldu. Sonrakı vaxtın ilkin vaxtdan fərqi **{change:+.3f} ms** oldu. `Index Scan` ilkin planda **{before_scan}**, sonrakı planda **{after_scan}**. İndeksdən əvvəl və sonra sorğunun nəticələri sətir-sətir yoxlanıldı. Vaxtlar bu lokal icraya aiddir. İndeks planda istifadə edilməyəndə vaxt fərqini indeksin sürət qazancı kimi ölçmək olmur.

<details>
<summary>EXPLAIN ANALYZE — indeksdən əvvəl</summary>

```text
{clean_plan(before_plan)}
```

</details>

<details>
<summary>EXPLAIN ANALYZE — indeksdən sonra</summary>

```text
{clean_plan(after_plan)}
```

</details>

## Parametrli filial axtarışı

Filial adı və sətir sayı `:branch_name` və `:row_limit` vasitəsilə SQLAlchemy-yə dəyər kimi ötürülür. **{lookup[0]}** üçün ilk **{len(lookup[1])}** nəticə qaytarıldı. Eyni ada bir apostrof əlavə ediləndə **{len(lookup[2])}** sətir qaytarıldı və sorğu uğurla tamamlandı. [SQL](queries/branch_lookup.sql)

## Sınanan üsullar

- DuckDB-də `range()` vasitəsilə təqvimin **{counts['dim_date']}** gününü bir `INSERT … SELECT` ilə yüklədim. Son tarixin də təqvimə düşməsi üçün yuxarı sərhədə bir gün əlavə olundu.
- `QUALIFY` aylıq reytinqi hesablandıqdan sonra süzgəcdən keçirdi və ilk **{top}** pillə üçün **{len(results['b'][1])}** sətir saxladı.

## İcra və müdafiə

```bash
python -m pip install -r requirements.txt
python gen_w3.py {sid}
python run.py {student_id} --report
python run.py {student_id} --top 2
```

Son əmr **b** sorğusunu ilk iki reytinq pilləsi üçün işlədir. Nəticə sətrlərinin sayı çıxışda göstərilir. Müdafiədə `queries/b_monthly_top_items.sql` faylında `DENSE_RANK` funksiyasını `RANK` ilə əvəz edib bərabər satışların növbəti pilləyə təsirini göstərmək də mümkündür.
''')
    Path('REPORT.md').write_text('\n'.join(output), encoding='utf-8')


def clean_plan(plan):
    return '\n'.join(line.rstrip() for line in plan.strip().splitlines())


def print_index_result(index_result):
    timings, slowest, _, after_median, _, after_plan = index_result
    print(f'Ən yavaş sorğu: {slowest}.')
    print(f'Əlavə indeksdən əvvəl: {timings[slowest]:.3f} ms. Sonra: {after_median:.3f} ms.')
    print(f'İndeksdən sonrakı planda Index Scan: {"var" if "Index Scan" in after_plan else "görünmür"}.')

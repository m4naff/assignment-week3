# Qərar jurnalı

| Qərar | Seçilən yanaşma | Alternativ və rədd edilmə səbəbi |
| --- | --- | --- |
| Faktın dənəvərliyi | Bir `event_id` bir satış hadisəsidir. `quantity` bilet sayını saxlayır. | Bilet başına sətri çoxaltmaq eyni hadisəni bir neçə dəfə saymağa səbəb ola bilərdi. Aylıq fakt seçsəydik, hadisə tarixi və tamaşaçı əlaqəsi itərdi. |
| Şəxs açarı | `person_sk` hər versiya üçün surroqat açardır. `person_id` versiyaları birləşdirən biznes açarıdır. | Faktı təkcə `person_id` ilə bağlamaq bir satışın konkret tarixdə hansı versiyaya aid olduğunu göstərməzdi. |
| Dəyişikliklərin tarixçəsi | Filial və plan SCD tip 2 ilə, başlanğıc daxil və bitiş xaric olmaqla saxlanılır. | SCD tip 1 keçmiş profil filialını əvəz edərdi. Tarixi filial üzrə gəliri cari vəziyyətlə müqayisə etmək mümkün olmazdı. |
| Eyni gündə dəyişiklik | Fayldakı son müşahidə həmin günün vəziyyətidir. Əvvəlki vəziyyətlə eyni dəyərlər yeni versiya yaratmır. | Eyni gündə bütün qeydləri ayrı versiya saxlamaq üçün saat dəyəri lazım olardı. Tarix sütunu yalnız gün dəqiqliyi verir. |
| Filial anlayışı | Hadisənin filialı satış yerini, profil filialı isə tamaşaçıya aid bölgünü göstərir. | Tək filial sütunundan istifadə iki müxtəlif analitik göstəricini qarışdırardı. |
| Film reytinqi | Satılan bilet sayına görə `DENSE_RANK` tətbiq olunur. | `ROW_NUMBER` eyni bilet sayını süni şəkildə ayrı yerlərə bölərdi. `RANK` isə bərabərlikdən sonra pillə atlayır və seçim ilk üç fərqli satış səviyyəsini əhatə etməyə bilər. |

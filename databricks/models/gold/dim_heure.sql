select heure_locale, format_string('%02d:00', heure_locale) as libelle_heure
from (select explode(sequence(0, 23)) as heure_locale)

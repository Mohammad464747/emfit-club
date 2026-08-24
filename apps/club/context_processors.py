from .models import SiteSetting


def site_settings(request):
    settings, _ = SiteSetting.objects.get_or_create(
        pk=1,
        defaults={
            "club_name": "Aleef Döner & Aleef Kasap",
            "address_tr": "Kayabaşı, Adnan Menderes Bulvarı, Park Mavera 1. Etap Sitesi, A04 Blok No:10 AB, 34494 Başakşehir/İstanbul, Türkiye",
            "address_ar": "كاياباشي، شارع عدنان مندريس، بارك مافيرا المرحلة الأولى، مبنى A04 رقم 10 AB، 34494 باشاك شهير/إسطنبول، تركيا",
            "address_en": "Kayabasi, Adnan Menderes Boulevard, Park Mavera Phase 1, A04 Block No:10 AB, 34494 Basaksehir/Istanbul, Türkiye",
            "phone_number": "+905053891640",
            "whatsapp_number": "+905053891640",
            "google_maps_place_or_query": "Aleef Döner & Aleef Kasap, Kayabaşı, Adnan Menderes Bulvarı, Park Mavera 1 Etap, A04 Blok No:10 AB, 34494 Başakşehir/İstanbul",
            "hero_title_tr": "Aleef Döner & Aleef Kasap",
            "hero_title_ar": "Aleef Döner & Aleef Kasap",
            "hero_title_en": "Aleef Döner & Aleef Kasap",
            "hero_subtitle_tr": "Dijital menü",
            "hero_subtitle_ar": "قائمة رقمية",
            "hero_subtitle_en": "Digital menu",
        },
    )
    return {"site_settings": settings}

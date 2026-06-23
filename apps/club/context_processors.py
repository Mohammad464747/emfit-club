from .models import SiteSetting


def site_settings(request):
    settings, _ = SiteSetting.objects.get_or_create(
        pk=1,
        defaults={
            "address_tr": "Sıralı Dükkanlar, Başakşehir, Toros Cd No:3/G, 34480 Başakşehir/İstanbul",
            "address_en": "Sıralı Dükkanlar, Başakşehir, Toros Cd No:3/G, 34480 Başakşehir/Istanbul",
            "phone_number": "+905053891640",
            "whatsapp_number": "+905053891640",
            "hero_title_tr": "Emfit Club",
            "hero_title_en": "Emfit Club",
        },
    )
    return {"site_settings": settings}

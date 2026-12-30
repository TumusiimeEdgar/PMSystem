import logging
from django.core.cache import cache
from django.db import DatabaseError

from .models import Prison, Convict, Remand, Offence, Ward

logger = logging.getLogger(__name__)
_CACHE_TTL = 60


def current_prison(request):
    try:
        station = getattr(request, "prison", None)
        if station is None:
            station = Prison.objects.filter(is_default=True).first()
    except DatabaseError:
        logger.exception("current_prison failed")
        station = None
    return {"station_name": station}


def prisoners_count(request):
    try:
        station = getattr(request, "prison", None)
        cache_key = f"pms:prisoners_count:{station.pk if station else 'none'}"
        data = cache.get(cache_key)
        if data is None:
            if station is None:
                data = {"total_convicts": 0, "total_remands": 0}
            else:
                data = {
                    "total_convicts": Convict.objects.filter(prison=station).count(),
                    "total_remands": Remand.objects.filter(prison=station).count(),
                }
            data["total_prisoners"] = data["total_convicts"] + data["total_remands"]
            cache.set(cache_key, data, _CACHE_TTL)
        return data
    except DatabaseError:
        logger.exception("Prisoners count failed")
        return {
            "total_convicts": 0,
            "total_remands": 0,
            "total_prisoners": 0
        }


def offences_count(request):
    try:
        value = cache.get("pms:offences_count")
        if value is None:
            value = Offence.objects.count()
            cache.set("pms:offences_count", value, _CACHE_TTL)
        return {"total_offences": value}
    except DatabaseError:
        logger.exception("Offences count failed")
        return {"total_offences": 0}


def wards_count(request):
    try:
        value = cache.get("pms:wards_count")
        if value is None:
            value = Ward.objects.count()
            cache.set("pms:wards_count", value, _CACHE_TTL)
        return {"total_wards": value}
    except DatabaseError:
        logger.exception("Wards count failed")
        return {"total_wards": 0}

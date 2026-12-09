from .models import Prison, Convict, Remand, Offence, Ward


def current_prison(request):
    station = Prison.objects.filter(is_default=True).first()

    if not station:
        station = Prison.objects.first()
    return {'station_name': station}


def prisoners_count(request):
    try:
        total_convicts = Convict.objects.count()
        total_remands = Remand.objects.count()
        total_prisoners = total_convicts + total_remands

        return {
            'total_convicts': total_convicts,
            'total_remands': total_remands,
            'total_prisoners': total_prisoners,
        }
    except:
        return {
            'total_convicts': 0,
            'total_remands': 0,
            'total_prisoners': 0,
        }

def offences_count(request):
    try:
        total_offences = Offence.objects.count()
        return {
            'total_offences': total_offences,
        }
    except:
        return {
            'total_offences': 0,
        }


def wards_count(request):
    try:
        total_wards = Ward.objects.count()
        return {
            'total_wards': total_wards,
        }
    except:
        return {
            'total_wards': 0,
        }


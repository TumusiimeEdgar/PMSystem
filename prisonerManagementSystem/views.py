from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout
from django.db.models import ProtectedError
from django.contrib import messages
from prisonerManagementSystem.user.forms import UserRegisterForm, UserLoginForm
from django.contrib.auth.decorators import login_required
from prisonerManagementSystem import admissionForms
from prisonerManagementSystem.models import Convict, Remand, Prison, Ward, Offence
from django.db.models import Q


def register_view(request):
    if request.method == 'POST':
        form= UserRegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('home')
    else:
        form = UserRegisterForm()
    return render(request, 'user/accounts/register.html', {'form': form})



def login_view(request):
    if request.method == 'POST':
        form = UserLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            form
            return redirect('home')
    else:
        form = UserLoginForm()
    return render(request, 'user/accounts/login.html', {'form': form})


def logout_view(request):
    if request.method == 'POST':
        logout(request)
        return redirect('login')
    else:
        return redirect('login')


@login_required
def home_view(request):
    return render(request, 'home.html'  )


# ___CONVICTS VIEWS___
def convict_create_view(request):
    convict_form = admissionForms.ConvictForm()
    if request.method == 'POST':
        convict_form = admissionForms.ConvictForm(request.POST)
        if convict_form.is_valid():
            convict_form.save()
            return redirect('convicts_list')
        else:
            convict_form = admissionForms.ConvictForm()
    return render(request, 'convicts/convicts_create.html', {'form': convict_form})


def convicts_list_view(request):
    query = request.GET.get('q', '').strip()
    convicts_list = Convict.objects.select_related('offence', 'ward_allocated').all().order_by('-date_of_admission')

    if query:
        convicts_list = convicts_list.filter(
            Q(prisoner_number__icontains=query) |
            Q(name__icontains=query) |
            Q(offence__offence__icontains=query) |
            Q(ward_allocated__ward_name__icontains=query)
        )[:100]

    return render(request, 'convicts/convicts_list.html',
                  {
                      'convicts_list': convicts_list,
                      'total_convicts': convicts_list.count(),
                      'query': query,
                  })


def convict_detail_view(request, prs_id):
    convict_details = get_object_or_404(Convict, prs_id=prs_id)
    form = admissionForms.ConvictViewForm(instance=convict_details)
    return render(request, 'convicts/convict_details.html', {
        'form': form,
        'convict_details': convict_details
    })


def convict_update_view(request, prs_id):
    convict = get_object_or_404(Convict, prs_id=prs_id)
    if request.method == 'POST':
        form = admissionForms.ConvictForm(request.POST, instance=convict)
        if form.is_valid():
            form.save()
            return redirect('convicts_list')
        else:
            print(form.errors)
    else:
        form = admissionForms.ConvictForm(instance=convict)
    return render(request, 'convicts/convicts_update.html', {
        'form': form,
        'wards': Ward.objects.all(),
        'offences': Offence.objects.all(),
    })


def convict_delete_view(request, prs_id):
    convict = get_object_or_404(Convict, prs_id=prs_id)
    if request.method == 'POST':
        convict.delete()
        return redirect('convicts_list')
    return render(request, 'convicts/convict_delete.html', {'convict': convict})


# ___REMAND VIEWS___
def remand_create_view(request):
    remand_form = admissionForms.RemandForm()
    if request.method == 'POST':
        remand_form = admissionForms.RemandForm(request.POST)
        if remand_form.is_valid():
            remand_form.save()
            return redirect('remands_list')
    return render(request, 'remands/remand_create.html', {'form': remand_form})


def remands_list_view(request):
    query = request.GET.get('q', '').strip()
    remands_list = Remand.objects.select_related('offence', 'ward_allocated').all().order_by('-date_of_admission')

    if query:
        remands_list = remands_list.filter(
            Q(prisoner_number__icontains=query) |
            Q(name__icontains=query) |
            Q(offence__offence__icontains=query) |
            Q(ward_allocated__ward_name__icontains=query)
        )[:100]

    return render(request, 'remands/remands_list.html',
                  {
                      'remands_list': remands_list,
                      'total_remands': remands_list.count(),
                      'query': query,
                  })


def remand_detail_view(request, prs_id):
    remand_details = get_object_or_404(Remand, prs_id=prs_id)
    form = admissionForms.RemandViewForm(instance=remand_details)
    return render(request, 'remands/remand_details.html', {
        'form': form,
        'remand_details': remand_details
    })


def remand_update_view(request, prs_id):
    remand = get_object_or_404(Remand, prs_id=prs_id)
    form = admissionForms.RemandForm(instance=remand)
    if request.method == 'POST':
        form = admissionForms.RemandForm(request.POST, instance=remand)
        if form.is_valid():
            form.save()
            return redirect('remands_list')
    else:
        form = admissionForms.RemandForm(instance=remand)
    return render(request, 'remands/remand_update.html', {
        'form': form,
        'wards': Ward.objects.all(),
        'offences': Offence.objects.all(),
    })

def remand_delete_view(request, prs_id):
    remand = get_object_or_404(Remand, prs_id=prs_id)
    if request.method == 'POST':
        remand.delete()
        return redirect('remands_list')
    return render(request, 'remands/remand_delete.html', {'remand': remand})


# ___OFFENCE VIEWS___
def offence_create_view(request):
    offence_form = admissionForms.OffenceForm()
    if request.method == 'POST':
        offence_form = admissionForms.OffenceForm(request.POST)
        if offence_form.is_valid():
            offence_form.save()
            return redirect('offences_list')
        else:
            offence_form = admissionForms.OffenceForm()
    return render(request, 'offences/offence_create.html', {'form': offence_form})


def offences_list_view(request):
    query = request.GET.get('q', '').strip()
    offences_list = Offence.objects.all()

    if query:
        offences_list = offences_list.filter(
            Q(offence__icontains=query)
        )

    return render(request, 'offences/offences_list.html',
                  {
                      'offences_list': offences_list,
                      'total_offences': offences_list.count(),
                      'query': query,
                  })


def offence_delete_view(request, offence_id):
    offence = get_object_or_404(Offence, offence_id=offence_id)
    if request.method == 'POST':
        offence.delete()
        return redirect('offences_list')
    return render(request, 'offences/offence_delete.html', {'offence': offence})

# ___WARD VIEWS___
def ward_create_view(request):
    ward_form = admissionForms.WardForm()
    if request.method == 'POST':
        ward_form = admissionForms.WardForm(request.POST)
        if ward_form.is_valid():
            ward_form.save()
            return redirect('wards_list')
        else:
            ward_form = admissionForms.WardForm()
    return render(request, 'wards/ward_create.html', {'form': ward_form})


def wards_list_view(request):
    query = request.GET.get('q', '').strip()
    wards_list = Ward.objects.all()

    if query:
        wards_list = wards_list.filter(
            Q(ward_name__icontains=query)
        )[:10]

    return render(request, 'wards/wards_list.html',
                  {
                      'wards_list': wards_list,
                      'total_wards': Ward.objects.count(),
                      'query': query,
                  })


def ward_delete_view(request, ward_id):
    ward = get_object_or_404(Ward, ward_id=ward_id)
    if request.method == 'POST':
        name = ward.ward_name
        try:
            ward.delete()
            messages.success(request, f'Ward {name} deleted Successfully')
            return redirect('wards_list')
        except ProtectedError:
            messages.error(request, f'Cannot delete {name} - it still has prisoners locked in it')
            return redirect('wards_list')
    return render(request, 'wards/ward_delete.html', {'ward': ward})

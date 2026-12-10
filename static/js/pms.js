document.addEventListener("DOMContentLoaded", function () {
    const dob = document.getElementById('id_dob');
    const doa = document.getElementById('id_doa');
    const ageField = document.getElementById('id_age');

    function calculateAge() {
        if(!dob.value || !doa.value) return 0;
        let birth = new Date(dob.value)
        let admission = new Date(doa.value)

        if (admission < birth){
            ageField.value = '';
            alert('Date of admission cannot be before date of Birth');
            return;
        }
        let age = admission.getFullYear() - birth.getFullYear();
        let m = admission.getMonth() - birth.getMonth();

        if (m < 0 || (m === 0 && admission.getDate() < birth.getDate())){
            age--;
        }
        ageField.value = age;
    }
    dob.addEventListener('change', calculateAge);
    doa.addEventListener('change', calculateAge);
});


// PIN input component
// Used for leader login
document.addEventListener('DOMContentLoaded', function () {
    const pinInput = document.getElementById('pin');
    if (pinInput) {
        pinInput.addEventListener('input', function () {
            this.value = this.value.replace(/\D/g, '').slice(0, 4);
        });
    }
});

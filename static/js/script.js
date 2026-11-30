// Prevent selecting a past date on the booking form
document.addEventListener("DOMContentLoaded", function () {
    var dateInput = document.getElementById("id_date");
    if (dateInput) {
        var today = new Date().toISOString().split("T")[0];
        dateInput.setAttribute("min", today);
    }
});

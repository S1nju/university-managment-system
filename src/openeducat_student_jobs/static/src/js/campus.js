/* ENPO Campus Hub Frontend Script */
(function () {
    "use strict";
    document.addEventListener("DOMContentLoaded", function () {
        document.querySelectorAll(".o_footer_logo img").forEach(function (img) {
            img.src = "/openeducat_student_jobs/static/src/img/enpo_logo.png";
            img.alt = "ENPO Oran";
            img.title = "ENPO Oran";
            img.style.maxHeight = "72px";
            img.style.width = "auto";
        });
    });
})();

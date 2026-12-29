(function () {
    "use strict";

    /* ----- Utilities ----- */
    function $(sel, root) {
        return (root || document).querySelector(sel);
    }

    function $all(sel, root) {
        return Array.prototype.slice.call((root || document).querySelectorAll(sel));
    }

    function parseDate(value) {
        if (!value) return null;
        let parts = String(value).split("-");
        if (parts.length !== 3) return null;
        let y = parseInt(parts[0], 10), m = parseInt(parts[1], 10), d = parseInt(parts[2], 10);
        if (!y || !m || !d) return null;
        let dt = new Date(y, m - 1, d);
        if (dt.getFullYear() !== y || dt.getMonth() !== m - 1 || dt.getDate() !== d) return null;
        return dt;
    }

    function ageBetween(birth, on) {
        let age = on.getFullYear() - birth.getFullYear();
        let m = on.getMonth() - birth.getMonth();
        if (m < 0 || (m === 0 && on.getDate() < birth.getDate())) age--;
        return age;
    }

    /* ----- Age auto-calculation (convict / remand admission forms) ----- */
    function initAgeCalculator() {
        let dob = $("#id_dob") || $("[name='dob']") || $("[name='date_of_birth']");
        let doa = $("#id_doa") || $("[name='doa']") || $("[name='date_of_admission']");
        let ageField = $("#id_age") || $("[name='age']") || $("[name='age_on_admission']");
        if (!dob || !doa || !ageField) return;

        function calculateAge() {
            let birth = parseDate(dob.value);
            let admission = parseDate(doa.value);
            if (!birth || !admission) {
                ageField.value = "";
                return;
            }
            if (admission < birth) {
                ageField.value = "";
                if (!calculateAge._warned || calculateAge._warned !== doa.value) {
                    calculateAge._warned = doa.value;
                    alert("Date of admission cannot be before date of birth.");
                }
                return;
            }
            let age = ageBetween(birth, admission);
            if (age < 0 || age > 130) {
                ageField.value = "";
                return;
            }
            ageField.value = age;
        }

        dob.addEventListener("change", calculateAge);
        doa.addEventListener("change", calculateAge);
        calculateAge();
    }

    /* ----- Search-form live filtering + debounce (list pages) ----- */
    function initLiveSearch() {
        let searchBox = $("#q");
        let searchForm = $("#searchForm");
        let table = $("#table");
        if (!searchBox || !searchForm || !table) return;

        let rows = $all("tbody tr", table);

        searchBox.addEventListener("input", function () {
            let text = searchBox.value.toLowerCase();
            rows.forEach(function (row) {
                let matches = row.textContent.toLowerCase().indexOf(text) !== -1;
                row.style.display = matches ? "" : "none";
            });
        });

        let typingTimer;
        searchBox.addEventListener("keyup", function () {
            clearTimeout(typingTimer);
            typingTimer = setTimeout(function () {
                let len = searchBox.value.length;
                if (len === 0 || len >= 3) {
                    searchForm.submit();
                }
            }, 1000);
        });
    }

    /* ----- Back-to-top button ----- */
    function initBackToTop() {
        let btn = $("#backToTop");
        if (!btn) return;

        function toggle() {
            let y = document.body.scrollTop || document.documentElement.scrollTop;
            btn.style.display = y > 200 ? "block" : "none";
        }

        window.addEventListener("scroll", toggle, {passive: true});
        toggle();

        btn.addEventListener("click", function () {
            window.scrollTo({top: 0, behavior: "smooth"});
        });
    }

    /* ----- Auto-dismiss alerts ----- */
    function initAutoDismissAlerts() {
        let alerts = $all(".auto-dismiss");
        alerts.forEach(function (alert) {
            setTimeout(function () {
                alert.classList.remove("show");
                setTimeout(function () {
                    if (alert.parentNode) alert.parentNode.removeChild(alert);
                }, 200);
            }, 3000);
        });
    }

    /* ----- Bootstrap tooltips/popovers ----- */
    function initBootstrapEnhancements() {
        if (typeof window.bootstrap === "undefined") return;
        $all('[data-bs-toggle="tooltip"]').forEach(function (el) {
            try {
                new window.bootstrap.Tooltip(el);
            } catch (e) {
            }
        });
        $all('[data-bs-toggle="popover"]').forEach(function (el) {
            try {
                new window.bootstrap.Popover(el);
            } catch (e) {
            }
        });
    }

    /* ----- Prevent double-submit on POST forms ----- */
    function initDoubleSubmitGuard() {
        $all("form").forEach(function (form) {
            if ((form.getAttribute("method") || "").toLowerCase() === "get") return;

            form.addEventListener("submit", function (e) {
                if (form.dataset.submitting === "1") {
                    e.preventDefault();
                    return;
                }
                form.dataset.submitting = "1";
                setTimeout(function () {
                    form.dataset.submitting = "0";
                }, 8000);

                $all("button[type='submit'], input[type='submit']", form).forEach(function (btn) {
                    btn.disabled = true;
                    setTimeout(function () {
                        btn.disabled = false;
                    }, 8000);
                });
            });
        });
    }

    /* ----- AJAX Searchable Prisoner Dropdown (Tom Select) ----- */
    function initPrisonerSearchSelect() {
        let selectEl = $("#id_record_prisoner");
        if (!selectEl || typeof window.TomSelect === "undefined") return;

        let searchUrl = selectEl.dataset.searchUrl;
        if (!searchUrl) return;

        new window.TomSelect(selectEl, {
            valueField: "value",
            labelField: "text",
            searchField: "text",
            load: function (query, callback) {
                if (!query.length) return callback();
                fetch(searchUrl + "?q=" + encodeURIComponent(query))
                    .then(function (r) {
                        return r.json();
                    })
                    .then(function (json) {
                        callback(json.results || []);
                    })
                    .catch(function () {
                        callback();
                    });
            },
            preload: false,
            maxOptions: 25,
            placeholder: "Type at least 1 character...",
            render: {
                option: function (data, escape) {
                    return '<div>' + escape(data.text) + '</div>';
                }
            }
        });
    }

    /* ----- Boot ----- */
    function boot() {
        initAgeCalculator();
        initLiveSearch();
        initBackToTop();
        initAutoDismissAlerts();
        initBootstrapEnhancements();
        initDoubleSubmitGuard();
        initPrisonerSearchSelect();
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", boot);
    } else {
        boot();
    }

    window.PMS = {parseDate: parseDate, ageBetween: ageBetween};
})();
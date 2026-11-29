// Small helpers for every admin page: textareas that grow with their text,
// and image fields that preview a newly chosen file before upload.
(function () {
    'use strict';

    function grow(el) {
        el.style.height = 'auto';
        el.style.height = (el.scrollHeight + 2) + 'px';
    }

    function setUp(root) {
        root.querySelectorAll('textarea.admin-autogrow').forEach(function (el) {
            if (el.dataset.autogrow) return;
            el.dataset.autogrow = '1';
            grow(el);
        });
    }

    document.addEventListener('input', function (e) {
        if (e.target.matches && e.target.matches('textarea.admin-autogrow')) grow(e.target);
    });

    document.addEventListener('change', function (e) {
        var input = e.target;
        if (!input.matches || !input.matches('.admin-image-field input[type=file]')) return;
        var img = input.closest('.admin-image-field').querySelector('.admin-image-preview');
        if (img && input.files && input.files[0]) {
            img.src = URL.createObjectURL(input.files[0]);
            img.hidden = false;
        }
    });

    document.addEventListener('DOMContentLoaded', function () { setUp(document); });
    // Rows added with "Add another" in inlines.
    document.addEventListener('formset:added', function (e) { setUp(e.target); });
    window.addEventListener('resize', function () {
        document.querySelectorAll('textarea.admin-autogrow').forEach(grow);
    });
})();

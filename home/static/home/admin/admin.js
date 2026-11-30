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

// ---- Languages -------------------------------------------------------------
// Translated fields come once per language (title_en, title_hr; added by
// django-modeltranslation with the class "mt"). A bar at the top of each form
// shows English, Croatian or both; Croatian fields show the English text as a
// placeholder, and empty ones are marked until they're filled in.
(function () {
    'use strict';

    var KEY = 'admin-edit-language';
    var DEFAULT = 'en';

    // The languages switched on (Site Configuration > Languages), from the
    // <meta name="admin-languages" content="en:English,hr:Hrvatski"> in
    // base_site.html. Fields in other languages are kept in the form (so
    // saving doesn't erase them) but hidden.
    var NAMES = {};
    var ENABLED = [];
    (function () {
        var meta = document.querySelector('meta[name="admin-languages"]');
        (meta ? meta.content : 'en:English').split(',').forEach(function (pair) {
            var i = pair.indexOf(':');
            if (i < 1) return;
            var code = pair.slice(0, i);
            NAMES[code] = pair.slice(i + 1);
            ENABLED.push(code);
        });
        if (ENABLED.indexOf(DEFAULT) === -1) ENABLED.unshift(DEFAULT);
    })();

    function isOff(lang) { return ENABLED.indexOf(lang) === -1; }

    // Hide everything in a language that's switched off.
    function markOff(root) {
        root.querySelectorAll('[data-lang]').forEach(function (el) {
            el.classList.toggle('admin-lang-off', isOff(el.dataset.lang));
        });
    }

    // Show only the chosen language's fields, or all of them side by side.
    function showMode(mode) {
        document.querySelectorAll('[data-lang]').forEach(function (el) {
            el.classList.toggle('admin-lang-hidden', mode !== 'both' && el.dataset.lang !== mode);
        });
    }

    function langOf(el) {
        var m = /_([a-z]{2}(?:_[a-z]+)?)$/.exec(el.name || '');
        return m ? m[1] : null;
    }

    function translatedFields(root) {
        return Array.prototype.filter.call(
            root.querySelectorAll('input.mt, textarea.mt, select.mt'),
            function (el) { return langOf(el); }
        );
    }

    // What to hide for a field: its table column, its box in a multi-field
    // row, or its whole row.
    function holderOf(el) {
        var td = el.closest('td');
        if (td) return td;
        return el.closest('.fieldBox') || el.closest('.form-row');
    }

    function counterpart(el, lang) {
        var name = el.name.replace(/_[a-z]{2}(?:_[a-z]+)?$/, '_' + lang);
        return el.form ? el.form.elements[name] : null;
    }

    function markMissing(el) {
        if (langOf(el) === DEFAULT) return;
        var holder = holderOf(el);
        if (holder) holder.classList.toggle('admin-missing', !el.value.trim());
    }

    function setUp(root) {
        translatedFields(root).forEach(function (el) {
            var lang = langOf(el);
            var holder = holderOf(el);
            if (holder) holder.dataset.lang = lang;
            if (lang !== DEFAULT) {
                var source = counterpart(el, DEFAULT);
                if (source && source.value && !el.getAttribute('placeholder')) {
                    var text = source.value.replace(/\s+/g, ' ').trim();
                    el.setAttribute('placeholder', text.length > 220 ? text.slice(0, 220) + '…' : text);
                }
                markMissing(el);
            }
        });
        // Side by side: fieldsets with translated rows become two columns
        // (English left, Croatian right); everything else spans both.
        root.querySelectorAll('fieldset.module').forEach(function (fs) {
            if (!fs.querySelector('.form-row[data-lang]')) return;
            fs.classList.add('admin-bilingual');
            Array.prototype.forEach.call(fs.children, function (child) {
                if (!(child.matches('.form-row[data-lang]'))) child.classList.add('admin-span');
            });
        });
        // Table headers carry the field name (class "column-text_hr").
        root.querySelectorAll('.tabular thead th[class*="column-"]').forEach(function (th) {
            var m = /column-\S+?_([a-z]{2})(?:\s|$)/.exec(th.className);
            if (m && m[1].length === 2) th.dataset.lang = m[1];
        });
        markOff(root);
        showMode(document.documentElement.dataset.editLang || DEFAULT);
    }

    function apply(mode, remember) {
        document.documentElement.dataset.editLang = mode;
        showMode(mode);
        document.querySelectorAll('.admin-langbar button').forEach(function (b) {
            b.classList.toggle('active', b.dataset.mode === mode);
            b.setAttribute('aria-pressed', b.dataset.mode === mode ? 'true' : 'false');
        });
        if (remember !== false) {
            try { localStorage.setItem(KEY, mode); } catch (e) { /* storage off */ }
        }
        document.dispatchEvent(new CustomEvent('admin:language', { detail: mode }));
    }
    window.adminSetEditLanguage = apply;

    function stored() {
        try { return localStorage.getItem(KEY); } catch (e) { return null; }
    }

    function buildBar(langs) {
        var bar = document.createElement('div');
        bar.className = 'admin-langbar';
        bar.setAttribute('role', 'group');
        bar.setAttribute('aria-label', 'Language to edit');
        var label = document.createElement('span');
        label.textContent = 'Editing';
        bar.appendChild(label);
        langs.concat(['both']).forEach(function (mode) {
            var b = document.createElement('button');
            b.type = 'button';
            b.dataset.mode = mode;
            b.textContent = mode === 'both' ? 'Side by side' : (NAMES[mode] || mode.toUpperCase());
            b.addEventListener('click', function () { apply(mode); });
            bar.appendChild(b);
        });
        return bar;
    }

    document.addEventListener('DOMContentLoaded', function () {
        var form = document.querySelector('#content-main form');
        if (!form) return;
        var fields = translatedFields(form);
        if (!fields.length) return;
        var langs = [];
        fields.forEach(function (el) {
            var l = langOf(el);
            if (langs.indexOf(l) === -1 && !isOff(l)) langs.push(l);
        });
        langs.sort(function (a, b) { return a === DEFAULT ? -1 : b === DEFAULT ? 1 : a.localeCompare(b); });
        setUp(form);
        // Only English switched on: no bar, just the English fields.
        if (langs.length < 2) {
            apply(DEFAULT, false);
            return;
        }
        // The blog post editor places its own bar (data-langbar); other forms
        // get one above their first section.
        var slot = form.querySelector('[data-langbar]');
        var bar = buildBar(langs);
        if (slot) slot.appendChild(bar);
        else form.insertBefore(bar, form.querySelector('fieldset, .inline-group') ? form.firstElementChild.nextSibling : form.firstChild);
        var mode = stored();
        if (mode !== 'both' && langs.indexOf(mode) === -1) mode = form.querySelector('[data-langbar]') ? DEFAULT : 'both';
        apply(mode);
    });

    document.addEventListener('input', function (e) {
        if (e.target.classList && e.target.classList.contains('mt')) markMissing(e.target);
    });
    document.addEventListener('formset:added', function (e) { setUp(e.target); });
})();

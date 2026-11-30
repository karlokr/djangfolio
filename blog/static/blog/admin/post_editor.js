// Blog post editor in the admin: toolbar, view modes, focus mode, shortcuts,
// image upload, counters, scroll sync and a preview rendered like the post
// page (highlight.js + KaTeX). The Markdown preview itself comes from
// django-markdownx, which re-renders on every "input" event.
(function () {
    'use strict';

    function ready(fn) {
        if (document.readyState !== 'loading') fn();
        else document.addEventListener('DOMContentLoaded', fn);
    }

    // Programmatic "input" events (to render a preview) aren't edits.
    var refreshing = false;

    function setupEditor(root, form) {
        var ta = root.querySelector('textarea.markdownx-editor');
        var preview = root.querySelector('.markdownx-preview');
        if (!ta || !preview) return;

        // ---- Preview: highlight code and typeset math --------------------
        function enhancePreview() {
            if (window.hljs) {
                preview.querySelectorAll('pre code').forEach(function (el) { window.hljs.highlightElement(el); });
            }
            if (window.renderMathInElement) {
                window.renderMathInElement(preview, {
                    delimiters: [
                        { left: '\\(', right: '\\)', display: false },
                        { left: '\\[', right: '\\]', display: true }
                    ],
                    throwOnError: false
                });
            }
        }
        // markdownx fires its events on the wrapper around the textarea.
        ta.parentNode.addEventListener('markdownx.update', enhancePreview);
        // Render the saved post right away rather than on first keystroke.
        function refresh() {
            refreshing = true;
            ta.dispatchEvent(new Event('input', { bubbles: true }));
            refreshing = false;
        }
        window.addEventListener('load', refresh);

        // ---- Text helpers -------------------------------------------------
        function replaceSelection(text, selectStart, selectEnd) {
            var start = ta.selectionStart, end = ta.selectionEnd;
            ta.focus();
            ta.setSelectionRange(start, end);
            // execCommand keeps the browser's undo history; fall back if absent.
            if (!document.execCommand || !document.execCommand('insertText', false, text)) {
                ta.setRangeText(text, start, end, 'end');
            }
            if (selectStart !== undefined) {
                ta.setSelectionRange(start + selectStart, start + (selectEnd === undefined ? selectStart : selectEnd));
            }
            ta.dispatchEvent(new Event('input', { bubbles: true }));
        }

        function wrap(before, after, placeholder) {
            var sel = ta.value.slice(ta.selectionStart, ta.selectionEnd);
            if (sel && sel.startsWith(before) && sel.endsWith(after) && sel.length >= before.length + after.length) {
                var inner = sel.slice(before.length, sel.length - after.length);
                replaceSelection(inner, 0, inner.length);
                return;
            }
            var body = sel || placeholder;
            replaceSelection(before + body + after, before.length, before.length + body.length);
        }

        function lineRange() {
            var v = ta.value;
            var start = v.lastIndexOf('\n', ta.selectionStart - 1) + 1;
            var end = v.indexOf('\n', ta.selectionEnd);
            if (end === -1) end = v.length;
            return [start, end];
        }

        function prefixLines(makePrefix, strip) {
            var r = lineRange();
            ta.setSelectionRange(r[0], r[1]);
            var lines = ta.value.slice(r[0], r[1]).split('\n');
            var all = lines.every(function (l) { return strip.test(l); });
            var out = lines.map(function (l, i) {
                return all ? l.replace(strip, '') : makePrefix(i) + l.replace(strip, '');
            }).join('\n');
            replaceSelection(out, 0, out.length);
        }

        function block(text, selFrom, selTo) {
            // Put a block on its own lines, with a blank line around it.
            var v = ta.value, s = ta.selectionStart;
            var pre = s === 0 || v.slice(0, s).endsWith('\n\n') ? '' : (v.slice(0, s).endsWith('\n') ? '\n' : '\n\n');
            var post = v.slice(ta.selectionEnd).startsWith('\n') ? '\n' : '\n\n';
            replaceSelection(pre + text + post, pre.length + selFrom, pre.length + selTo);
        }

        var actions = {
            bold: function () { wrap('**', '**', 'bold text'); },
            italic: function () { wrap('*', '*', 'italic text'); },
            strike: function () { wrap('~~', '~~', 'struck text'); },
            code: function () { wrap('`', '`', 'code'); },
            heading: function () {
                var r = lineRange();
                var line = ta.value.slice(r[0], r[1]);
                var m = /^(#{1,6})\s/.exec(line);
                var level = m ? m[1].length : 1;
                // Cycle ## -> ### -> plain -> ##
                var next = !m ? '## ' : (level >= 3 ? '' : '#'.repeat(level + 1) + ' ');
                ta.setSelectionRange(r[0], r[1]);
                var text = next + line.replace(/^#{1,6}\s/, '');
                replaceSelection(text, next.length, text.length);
            },
            quote: function () { prefixLines(function () { return '> '; }, /^>\s?/); },
            ul: function () { prefixLines(function () { return '- '; }, /^[-*]\s/); },
            ol: function () { prefixLines(function (i) { return (i + 1) + '. '; }, /^\d+\.\s/); },
            link: function () {
                var sel = ta.value.slice(ta.selectionStart, ta.selectionEnd);
                if (/^https?:\/\/\S+$/.test(sel)) {
                    replaceSelection('[link text](' + sel + ')', 1, 10);
                } else {
                    var t = sel || 'link text';
                    replaceSelection('[' + t + '](https://)', t.length + 3, t.length + 11);
                }
            },
            codeblock: function () {
                var sel = ta.value.slice(ta.selectionStart, ta.selectionEnd);
                var body = sel || 'code';
                block('```python\n' + body + '\n```', 3, 9);
            },
            table: function () {
                block('| Column | Column |\n| ------ | ------ |\n| Cell   | Cell   |', 2, 8);
            },
            math: function () {
                var sel = ta.value.slice(ta.selectionStart, ta.selectionEnd);
                if (sel.indexOf('\n') !== -1 || ta.value.slice(0, ta.selectionStart).endsWith('\n') || ta.selectionStart === 0) {
                    var body = sel || 'E = mc^2';
                    block('$$' + body + '$$', 2, 2 + body.length);
                } else {
                    wrap('$', '$', 'x^2');
                }
            },
            hr: function () { block('---', 3, 3); },
            image: function () { root.querySelector('.pe-image-input').click(); }
        };

        root.querySelectorAll('[data-md]').forEach(function (btn) {
            btn.addEventListener('mousedown', function (e) { e.preventDefault(); }); // keep the selection
            btn.addEventListener('click', function () { actions[btn.dataset.md](); });
        });

        // ---- Image upload button (same endpoint markdownx uses for drops) --
        var fileInput = root.querySelector('.pe-image-input');
        fileInput.addEventListener('change', function () {
            var file = fileInput.files[0];
            if (!file) return;
            var data = new FormData();
            data.append('image', file);
            var csrf = form.querySelector('input[name=csrfmiddlewaretoken]');
            root.classList.add('pe-uploading');
            fetch(ta.getAttribute('data-markdownx-upload-urls-path'), {
                method: 'POST',
                body: data,
                headers: { 'X-CSRFToken': csrf ? csrf.value : '', 'X-Requested-With': 'XMLHttpRequest' },
                credentials: 'same-origin'
            }).then(function (r) { return r.json(); }).then(function (res) {
                if (res.image_code) {
                    block(res.image_code, 2, 2);
                } else {
                    var msg = res.image ? [].concat(res.image).join(' ') : 'Upload failed.';
                    window.alert(msg);
                }
            }).catch(function () {
                window.alert('Upload failed.');
            }).finally(function () {
                root.classList.remove('pe-uploading');
                fileInput.value = '';
            });
        });

        // ---- View modes and focus mode ------------------------------------
        var modeKey = 'blog-post-editor-mode';
        function setMode(mode) {
            root.dataset.mode = mode;
            root.querySelectorAll('[data-mode]').forEach(function (b) {
                if (b === root) return;
                b.classList.toggle('pe-active', b.dataset.mode === mode);
                b.setAttribute('aria-pressed', b.dataset.mode === mode ? 'true' : 'false');
            });
            try { localStorage.setItem(modeKey, mode); } catch (e) { /* storage off */ }
            if (mode !== 'write') refresh();
        }
        var saved = null;
        try { saved = localStorage.getItem(modeKey); } catch (e) { /* storage off */ }
        // Split view needs room; narrow screens start in Write.
        setMode(saved || (window.innerWidth < 900 ? 'write' : 'split'));
        root.querySelectorAll('.pe-modes [data-mode]').forEach(function (b) {
            b.addEventListener('click', function () { setMode(b.dataset.mode); });
        });

        function setFocus(on) {
            root.classList.toggle('pe-focus', on);
            document.body.classList.toggle('pe-focus-on', on);
            if (on) ta.focus();
        }
        root.querySelector('[data-action=focus]').addEventListener('click', function () {
            setFocus(!root.classList.contains('pe-focus'));
        });

        // ---- Scroll the preview along with the editor (split view) ----------
        var syncing = false;
        function sync(from, to) {
            if (syncing || root.dataset.mode !== 'split') return;
            var max = from.scrollHeight - from.clientHeight;
            if (max <= 0) return;
            syncing = true;
            to.scrollTop = (from.scrollTop / max) * (to.scrollHeight - to.clientHeight);
            window.requestAnimationFrame(function () { syncing = false; });
        }
        ta.addEventListener('scroll', function () { sync(ta, preview); });
        preview.addEventListener('scroll', function () { sync(preview, ta); });


        root.peActions = actions;
        root.peSetFocus = setFocus;
    }

    ready(function () {
        var editors = document.querySelectorAll('.pe-editor');
        if (!editors.length) return;
        var form = editors[0].closest('form');

        // ---- Theme for code highlighting --------------------------------
        function syncCodeTheme() {
            var t = document.documentElement.getAttribute('data-theme');
            var dark = t === 'dark' || ((!t || t === 'auto') &&
                window.matchMedia('(prefers-color-scheme: dark)').matches);
            var light = document.getElementById('pe-hljs-light');
            var darkCss = document.getElementById('pe-hljs-dark');
            if (light) light.disabled = dark;
            if (darkCss) darkCss.disabled = !dark;
        }
        syncCodeTheme();
        new MutationObserver(syncCodeTheme).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
        window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', syncCodeTheme);

        editors.forEach(function (root) { setupEditor(root, form); });

        // ---- Keyboard shortcuts -------------------------------------------
        document.addEventListener('keydown', function (e) {
            var mod = e.ctrlKey || e.metaKey;
            if (mod && !e.shiftKey && !e.altKey && e.key.toLowerCase() === 's') {
                e.preventDefault();
                form.querySelector('button[name=_continue]').click();
                return;
            }
            if (e.key === 'Escape') {
                var focused = document.querySelector('.pe-editor.pe-focus');
                if (focused) focused.peSetFocus(false);
                return;
            }
            var root = e.target.closest && e.target.closest('.pe-editor');
            if (!root || !e.target.classList.contains('markdownx-editor') || !mod || e.altKey) return;
            var k = e.key.toLowerCase();
            if (k === 'b') { e.preventDefault(); root.peActions.bold(); }
            else if (k === 'i') { e.preventDefault(); root.peActions.italic(); }
            else if (k === 'k') { e.preventDefault(); root.peActions.link(); }
        });

        // ---- Titles: grow with their text, Enter moves on to the excerpt ---
        form.querySelectorAll('textarea.pe-title').forEach(function (title) {
            var grow = function () { title.style.height = 'auto'; title.style.height = title.scrollHeight + 'px'; };
            title.addEventListener('input', function () {
                if (/\n/.test(title.value)) title.value = title.value.replace(/\s*\n\s*/g, ' ');
                grow();
            });
            title.addEventListener('keydown', function (e) {
                if (e.key === 'Enter') {
                    e.preventDefault();
                    var pane = title.closest('[data-lang]') || form;
                    var next = pane.querySelector('[name^=excerpt]');
                    if (next) next.focus();
                }
            });
            window.addEventListener('resize', grow);
            document.addEventListener('admin:language', grow);
            grow();
        });

        // ---- Word count / reading time of the language shown, and counters ---
        var stats = document.getElementById('pe-stats');
        function visibleEditor() {
            var shown = Array.prototype.filter.call(editors, function (r) { return r.offsetParent !== null; });
            return shown[0] || editors[0];
        }
        function updateStats() {
            var ta = visibleEditor().querySelector('textarea.markdownx-editor');
            var text = ta.value.replace(/```[\s\S]*?```/g, ' ').replace(/[#*_>`~\[\]()!|-]/g, ' ');
            var words = (text.match(/\S+/g) || []).length;
            var minutes = Math.max(1, Math.round(words / 230));
            stats.textContent = words.toLocaleString() + ' words \u00b7 ' + minutes + ' min read';
        }
        form.addEventListener('input', function (e) {
            if (e.target.classList.contains('markdownx-editor')) updateStats();
        });
        document.addEventListener('admin:language', updateStats);
        updateStats();

        document.querySelectorAll('.pe-count').forEach(function (el) {
            var input = document.getElementById(el.dataset.countFor);
            var max = parseInt(el.dataset.countMax, 10);
            if (!input) return;
            function update() {
                var n = input.value.length;
                el.textContent = n + ' / ' + max;
                el.classList.toggle('pe-over', n > max);
            }
            input.addEventListener('input', update);
            update();
        });

        // ---- Featured image preview before upload ---------------------------
        var featured = form.querySelector('input[type=file][name=featured_image]');
        var featuredImg = document.getElementById('pe-featured-preview');
        if (featured && featuredImg) {
            featured.addEventListener('change', function () {
                var f = featured.files[0];
                if (!f) return;
                featuredImg.src = URL.createObjectURL(f);
                featuredImg.hidden = false;
            });
        }

        // ---- Warn before leaving with unsaved changes -------------------------
        var dirty = false;
        var dirtyNote = document.getElementById('pe-dirty');
        form.addEventListener('input', function (e) {
            if (e.target.classList.contains('pe-image-input') || refreshing) return;
            dirty = true;
            dirtyNote.hidden = false;
        });
        form.addEventListener('change', function (e) {
            if (e.target.classList.contains('pe-image-input')) return;
            dirty = true;
            dirtyNote.hidden = false;
        });
        form.addEventListener('submit', function () { dirty = false; });
        window.addEventListener('beforeunload', function (e) {
            if (dirty) { e.preventDefault(); e.returnValue = ''; }
        });
    });
})();

// Sidebar starts expanded at 256px (DESIGN.md §Layout: "CoreUI fixed sidebar
// (256px, collapsible to icons)"). The header hamburger toggles narrow; the
// user's choice is remembered in localStorage, so only a stored "narrow"
// collapses on load.
(function () {
    var key = 'cmt_sidebar_narrow';
    function sidebarEl() { return document.getElementById('sidebar'); }

    // Restore a stored narrow preference; no stored value = expanded default.
    if (localStorage.getItem(key) === '1') {
        document.addEventListener('DOMContentLoaded', function () {
            var sidebar = sidebarEl();
            if (!sidebar || !window.coreui || !coreui.Sidebar) return;
            var inst = coreui.Sidebar.getOrCreateInstance(sidebar);
            if (!sidebar.classList.contains('sidebar-narrow')) {
                inst.toggleNarrow();
            }
        });
    }

    // Persist the choice after a hamburger toggle (delegated; runs after
    // layout's own toggle handler below).
    document.addEventListener('click', function (e) {
        if (!e.target.closest('#sidebar-toggle')) return;
        setTimeout(function () {
            var sidebar = sidebarEl();
            if (!sidebar) return;
            if (sidebar.classList.contains('sidebar-narrow')) {
                localStorage.setItem(key, '1');
            } else {
                localStorage.removeItem(key);
            }
        }, 0);
    });
})();

// Theme toggle: CoreUI uses data-coreui-theme on <html>; persist in localStorage.
// Button copy comes from the template (data-label-light / data-label-dark) so it
// stays inside _t() i18n.
(function () {
    const saved = localStorage.getItem('cmt_theme');
    if (saved) document.documentElement.setAttribute('data-coreui-theme', saved);

    const btn = document.getElementById('theme-toggle');
    if (btn) {
        // Label of the action: dark theme offers "Light", light offers "Dark".
        const light = btn.dataset.labelLight || 'Light';
        const dark = btn.dataset.labelDark || 'Dark';
        const label = () => document.documentElement.getAttribute('data-coreui-theme') === 'dark' ? light : dark;
        btn.textContent = label();
        btn.addEventListener('click', () => {
            const next = document.documentElement.getAttribute('data-coreui-theme') === 'dark' ? 'light' : 'dark';
            document.documentElement.setAttribute('data-coreui-theme', next);
            localStorage.setItem('cmt_theme', next);
            btn.textContent = label();
        });
    }
})();

// Sidebar toggle: CoreUI v5 only wires [data-coreui-toggle] for elements INSIDE
// the sidebar (values "narrow"/"unfoldable"), so the header hamburger needs an
// explicit handler. Delegated on document + lazy coreui lookup so it survives
// late bundle parse or DOM re-renders. Desktop: minimize/maximize (sidebar-
// narrow). Mobile: show/hide the off-canvas sidebar (toggle()).
document.addEventListener('click', function (e) {
    if (!e.target.closest('#sidebar-toggle')) return;
    const sidebar = document.getElementById('sidebar');
    if (!sidebar || !window.coreui || !coreui.Sidebar) return;
    const inst = coreui.Sidebar.getOrCreateInstance(sidebar);
    // CoreUI sets --cui-is-mobile: true below the lg breakpoint (CSS media query).
    const isMobile = window.getComputedStyle(sidebar).getPropertyValue('--cui-is-mobile').trim() !== '';
    if (isMobile) {
        inst.toggle();
    } else {
        inst.toggleNarrow();
    }
});

// CoreUI v5 narrow sidebar intercepts nav-link clicks to unfold first,
// swallowing the navigation.  Force navigate on any sidebar nav-link click.
document.addEventListener('click', function (e) {
    var link = e.target.closest('.sidebar-nav a.nav-link[href]');
    if (link) {
        window.location.href = link.getAttribute('href');
    }
});

// Sidebar active-indicator bar — DESIGN.md §Motion "the one authored moment":
// a single square accent bar sliding between nav items as you navigate.
// The bar is `.sidebar-nav::before` (theme.css); this feeds it the active item's
// box and remembers the last slot in sessionStorage so it travels across a page
// relocation (every nav click is a full load) instead of teleporting.
// ponytail: sessionStorage is the whole state store — move to View Transitions
// when Safari ships them for same-document nav.
(function () {
    var nav = document.querySelector('.sidebar-nav');
    if (!nav) return;
    var KEY = 'cmt_nav_ind';

    // Active item's box in nav coordinates; null when it has no box to sit on
    // (no active link, a collapsed group, or a hidden off-canvas sidebar).
    function slot() {
        var link = nav.querySelector('.nav-link.active');
        if (!link) return null;
        var box = link.getBoundingClientRect();
        if (!box.height) return null;
        var base = nav.getBoundingClientRect();
        return {
            x: Math.round(box.left - base.left),
            y: Math.round(box.top - base.top),
            h: Math.round(box.height)
        };
    }

    function paint(box) {
        var s = nav.style;
        if (!box) { s.setProperty('--nav-ind-op', '0'); return; }
        s.setProperty('--nav-ind-x', box.x + 'px');
        s.setProperty('--nav-ind-y', box.y + 'px');
        s.setProperty('--nav-ind-h', box.h + 'px');
        s.setProperty('--nav-ind-op', '1');
        try { sessionStorage.setItem(KEY, JSON.stringify(box)); } catch (e) {}
    }

    var last = null;
    try { last = JSON.parse(sessionStorage.getItem(KEY) || 'null'); } catch (e) {}

    var target = slot();
    nav.classList.add('nav-ind-on');
    if (last && target && (last.y !== target.y || last.h !== target.h)) {
        // Paint the previous page's slot first, then slide to the real one.
        paint(last);
        requestAnimationFrame(function () {
            nav.classList.add('nav-ind-animate');
            paint(slot());
        });
    } else {
        nav.classList.add('nav-ind-animate');
        paint(target);
    }

    // Re-measure on every reflow: window resize, narrow toggle, group
    // expand/collapse. Reduced motion stays instant via theme.css.
    if (window.ResizeObserver) {
        var live = false;
        requestAnimationFrame(function () { live = true; });
        new ResizeObserver(function () { if (live) paint(slot()); }).observe(nav);
    } else {
        window.addEventListener('resize', function () { paint(slot()); });
    }
})();

// Sync button: POST /sync via fetch, show inline result.
// ponytail: blocks until done. Add SSE when sync exceeds 10s.
// Money formatter mirroring the Jinja `money` filter (main.py `_money`):
// USD -> $1,234.56, IDR -> Rp 2.825.370, negatives in parentheses, fixed
// en-US grouping so a client-rendered amount never follows the browser locale.
window.cmtMoney = function (value, currency) {
    var v = Number(value == null ? 0 : value) || 0;
    var neg = v < 0, a = Math.abs(v), s;
    if (String(currency || 'usd').toLowerCase() === 'idr') {
        s = 'Rp ' + Math.round(a).toLocaleString('en-US').replace(/,/g, '.');
    } else {
        s = '$' + a.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    }
    return neg ? '(' + s + ')' : s;
};

window.cmSyncSubmit = function (form) {
    const btn = document.getElementById('sync-btn');
    const label = document.getElementById('sync-btn-label');
    const out = document.getElementById('sync-result');
    const t = (k) => out ? out.dataset[k] || '' : '';
    const orig = label ? label.textContent : '';
    if (btn) btn.disabled = true;
    if (label) label.textContent = t('progress');
    if (out) out.textContent = '';

    fetch('/sync', {
        method: 'POST',
        credentials: 'same-origin',
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
        body: 'csrf_token=' + encodeURIComponent(
            (form && form.querySelector('input[name="csrf_token"]') || {}).value || '')
    })
        .then(function (r) {
            return r.json().then(function (body) { return { status: r.status, body: body }; });
        })
        .then(function (res) {
            const body = res.body || {};
            if (res.status === 200 && body.ok) {
                if (out) out.innerHTML = '<span class="text-success">&#10003; ' + t('ok') + '</span>';
            } else if (res.status === 403) {
                if (out) out.innerHTML = '<span class="text-danger">' + t('denied') + '</span>';
            } else {
                if (out) out.innerHTML = '<span class="text-danger">' + t('fail') + ': ' + (body.detail || t('unknown')) + '</span>';
            }
        })
        .catch(function (err) {
            if (out) out.innerHTML = '<span class="text-danger">' + t('fail') + ': ' + err + '</span>';
        })
        .then(function () {
            if (btn) btn.disabled = false;
            if (label) label.textContent = orig;
        });
    return false;
};
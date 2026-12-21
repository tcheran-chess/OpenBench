(function () {
    // When reports stop there is no SSE message to clear a stale prediction.
    setInterval(function () {
        document.querySelectorAll('[data-estimate-expires]').forEach(function (el) {
            if (Date.now() >= Number(el.dataset.estimateExpires) * 1000) {
                el.removeAttribute('data-estimate-expires');
                el.innerHTML = '<br>ETA pending · waiting for game results';
            }
        });
    }, 15000);

    if (!window.EventSource) return;

    var source = new EventSource('/api/sse/');

    source.addEventListener('message', function (e) {
        if (!e.data) return;

        var update;
        try {
            update = JSON.parse(e.data);
        } catch (err) {
            return;
        }

        var testId = String(update.test_id);

        if (update.finished && document.querySelector('[data-test-id="' + testId + '"]')) {
            location.reload();
            return;
        }

        var colour = update.colour || '';

        var shortHtml = '<strong>' + escapeHtml(update.short_stat_block).replace(/\n/g, '<br>') + (update.datagen_estimate || '') + '</strong>';
        document.querySelectorAll('[data-test-id="' + testId + '"][data-statblock="short"]').forEach(function (el) {
            el.className = 'statblock statblock-' + colour;
            el.innerHTML = shortHtml;
        });

        // The server escapes values inside the spans, and <pre> preserves newlines.
        document.querySelectorAll('[data-test-id="' + testId + '"][data-statblock="long"]').forEach(function (el) {
            el.innerHTML = update.long_stat_block;
        });
    });

    function escapeHtml(text) {
        return text
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;');
    }
}());

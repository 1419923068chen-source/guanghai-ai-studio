(function () {
    const WIDGET_URL = 'http://127.0.0.1:8189';

    function mountGuanghaiPanel() {
        if (document.getElementById('gh-widget-fab')) return;

        const fab = document.createElement('button');
        fab.id = 'gh-widget-fab';
        fab.type = 'button';
        fab.textContent = '🎨 广海生图';
        fab.title = '打开/收起广海生图悬浮窗 (127.0.0.1:8189)';

        const drawer = document.createElement('div');
        drawer.id = 'gh-widget-drawer';
        drawer.innerHTML = `
            <div id="gh-widget-header">
                <span>🎨 广海生图悬浮窗（P2 最终定版）</span>
                <button id="gh-widget-close" type="button" title="收起">✕</button>
            </div>
            <iframe id="gh-widget-frame" src="${WIDGET_URL}"></iframe>
        `;

        document.body.appendChild(fab);
        document.body.appendChild(drawer);

        fab.addEventListener('click', () => {
            drawer.classList.toggle('open');
        });
        drawer.querySelector('#gh-widget-close').addEventListener('click', () => {
            drawer.classList.remove('open');
        });
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', mountGuanghaiPanel);
    } else {
        mountGuanghaiPanel();
    }
})();

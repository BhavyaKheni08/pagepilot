(function () {
    const scriptTag = document.currentScript;
    const apiKey = scriptTag.getAttribute('data-api-key');
    const siteId = scriptTag.getAttribute('data-site-id');
    const WIDGET_HOST = 'http://localhost:8000'; // Default host
    const WIDGET_URL = `${WIDGET_HOST}/static/widget-app.html`;

    if (!apiKey || !siteId) {
        console.error('Sitekick: Missing api-key or site-id');
        return;
    }

    // Create container
    const container = document.createElement('div');
    container.id = 'sitekick-container';
    container.style.position = 'fixed';
    container.style.bottom = '20px';
    container.style.right = '20px';
    container.style.zIndex = '999999';
    container.style.width = '60px';
    container.style.height = '60px';
    container.style.transition = 'width 0.3s ease, height 0.3s ease';
    container.style.boxShadow = '0 4px 12px rgba(0,0,0,0.15)';
    container.style.borderRadius = '50%';
    container.style.overflow = 'hidden';

    // Create iframe
    const iframe = document.createElement('iframe');
    iframe.src = `${WIDGET_URL}?site_id=${siteId}&api_key=${apiKey}&parent_domain=${encodeURIComponent(window.location.host)}`;
    iframe.style.width = '100%';
    iframe.style.height = '100%';
    iframe.style.border = 'none';
    iframe.title = "Sitekick Chat Widget";

    container.appendChild(iframe);
    document.body.appendChild(container);

    // PostMessage Bridge
    window.addEventListener('message', (event) => {
        if (event.origin !== WIDGET_HOST) return;

        const data = event.data;
        if (data.type === 'SITEKICK_RESIZE') {
            if (data.expanded) {
                container.style.width = '380px';
                container.style.height = '600px';
                container.style.borderRadius = '12px';
            } else {
                container.style.width = '60px';
                container.style.height = '60px';
                container.style.borderRadius = '50%';
            }
        }
    });

    // Send context to iframe
    const sendContext = () => {
        if (iframe.contentWindow) {
            iframe.contentWindow.postMessage({
                type: 'SITEKICK_CONTEXT',
                payload: {
                    url: window.location.href,
                    title: document.title,
                    scrollDepth: window.scrollY / (document.body.scrollHeight - window.innerHeight) || 0
                }
            }, WIDGET_HOST);
        }
    };

    iframe.onload = sendContext;

    // Optional: Debounced scroll tracking
    let scrollTimeout;
    window.addEventListener('scroll', () => {
        clearTimeout(scrollTimeout);
        scrollTimeout = setTimeout(sendContext, 1000);
    });

})();

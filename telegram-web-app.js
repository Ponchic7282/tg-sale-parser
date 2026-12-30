(function() {
    var hash = window.location.hash.slice(1);
    var params = new URLSearchParams(hash);
    var initData = params.get('tgWebAppData') || '';
    if (!initData && window.location.search) {
        var searchParams = new URLSearchParams(window.location.search);
        initData = searchParams.get('tgWebAppData') || '';
    }
    window.Telegram = {
        WebApp: {
            initData: initData,
            expand: function() {
                if (window.TelegramWebviewProxy) {
                    window.TelegramWebviewProxy.postEvent('web_app_expand', '');
                }
            },
            showAlert: function(msg) {
                alert(msg);
            }
        }
    };
})();

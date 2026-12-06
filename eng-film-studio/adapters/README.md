# Tarayıcı adaptörleri (varsayılan: KAPALI)

Ücretsiz web üreticilerinin çoğu kullanım şartlarında otomatik erişimi yasaklar. Bir siteyi otomatikleştirmeden önce:
1. Sitenin kullanım şartlarını okuyun; otomasyona ve ticari kullanıma açıkça izin verdiğini doğrulayın.
2. `example.json.disabled` dosyasını `<site>.json` olarak kopyalayın, seçicileri doldurun,
   `"automation_permitted_verified": true` ve `"commercial_use": "yes"` yalnızca doğruladıysanız yazın.
3. `filmstudio config allow_browser_adapters=true` ve `pip install playwright && playwright install chromium`.

CAPTCHA / giriş / insan doğrulaması görülürse adaptör durur ve sizi uyarır; asla atlatmaya çalışmaz. Gizli API kullanılmaz.

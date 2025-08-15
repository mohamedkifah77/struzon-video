# Struzon Video Proxy

بروكسي لتشغيل روابط M3U8 على Blogger أو أي موقع مع دعم CORS.

## خطوات النشر على Render

1. أنشئ حساب على [https://render.com](https://render.com)
2. ارفع هذا المشروع إلى GitHub
3. في Render، اختر **New Web Service**
4. اربط حساب GitHub واختر المشروع
5. اجعل **Start Command**:
```
gunicorn app:app --bind 0.0.0.0:$PORT
```
6. بعد النشر، استخدم رابط:
```
https://YOUR_APP_NAME.onrender.com/proxy?url=LINK_TO_M3U8
```

## مثال كود HTML لـ Blogger:
```html
<video id="video" controls autoplay width="100%" height="auto"></video>
<script src="https://cdn.jsdelivr.net/npm/hls.js@latest"></script>
<script>
if (Hls.isSupported()) {
    var hls = new Hls();
    hls.loadSource("https://YOUR_APP_NAME.onrender.com/proxy?url=LINK_TO_M3U8");
    hls.attachMedia(document.getElementById('video'));
} else if (video.canPlayType('application/vnd.apple.mpegurl')) {
    video.src = "https://YOUR_APP_NAME.onrender.com/proxy?url=LINK_TO_M3U8";
}
</script>
```

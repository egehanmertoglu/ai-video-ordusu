AI VIDEO ORDUSU  (~/ai-video-ordusu)   araştırma tarihi: 16 Kasım 2026

KURULUM (tek sefer)
  1. https://aistudio.google.com/apikey -> anahtar al, billing aç (video ücretli tier'da)
  2. cp .env.example .env  ve GEMINI_API_KEY=... yaz
  3. uv tool install yt-dlp   (kuruldu)

KULLANIM (zincir)
  python3 ordu.py trend "konu" -n 20 --tiktok hesap1 hesap2   # bedava, LLM yok
  python3 ordu.py yaz   "konu" -n 3 --dil Turkish --notlar "nişin"  # Flash-Lite, free tier
  (data/plan_konu.json içini gözden geçir/düzenle)
  python3 ordu.py uret  plan_konu.json                          # sadece maliyet gösterir
  python3 ordu.py uret  plan_konu.json --onay --max-usd 5       # üretir -> out/konu/*.mp4 + *.txt
  python3 ordu.py test

ORDU = 3 ER
  Keşif  : yt-dlp ile YouTube Shorts arama + TikTok profil taraması (izlenme sıralı). Token 0.
  Yazar  : gemini-3.5-flash-lite + PROMPT.md (6 katman formülü). Sadece en iyi 8 trend başlığı bağlam olarak gider.
  Yönetmen: gemini-omni-1.2-flash (LMArena T2V #1, Kasım 2026), sesli video, 9:16, 3-15 sn, ~0.10$/sn.
  Model değişimi: .env içinde ORDU_LLM / ORDU_VIDEO.

NEDEN BU MODELLER (aracı yok = birinci taraf API)
  Google Omni 1.2 Flash : doğrudan Gemini API, tek anahtar LLM+video. Veo 3.1 preview 22 Eki 2026'da kapandı.
  OpenAI Sora 2 API     : 24 Eyl 2026'da kapandı, kullanma.
  Alternatif doğrudan   : Kling 3.0 (kling.ai API), Seedance 2.5 (BytePlus ModelArk ~0.15$/sn), Wan 3.0 (Alibaba).
  Lokal (M5 16GB)       : Wan 2.2/LTX-2.3 Mac'te saatler sürer (2 sn 480p ~1.5 saat M1 Max). Üretim için uygun değil.
  Higgsfield/fal/Runware/Apify = aracı, kullanılmadı.

İYİ PROMPT (PROMPT.md'de tam kural)
  Özne, Eylem, Mekan, Kamera, Işık, Ses + "no on-screen text, no logos". Omni'de negatif prompt ve ses parametresi
  yok: yazmadığın her şeyi model uydurur. İlk 1-2 sn hook. Tek klipte tek olay. <FIRST_FRAME> gibi etiketler kullanma.

AI OLARAK SOSYAL MEDYADA ARAMA (test edildi)
  YouTube : yt-dlp "ytsearchN:sorgu" çalışıyor, login yok.
  TikTok  : profil (@hesap) taraması yt-dlp ile çalışıyor; /tag/ çıkarıcı bozuk; keyword araması login'siz
            "Bir şeyler ters gitti" veriyor, /explore login'siz açılıyor. Keyword için: tarayıcıda bir kez
            TikTok'a giriş yap, ajan aynı oturumla arama sayfasını okur.
  Creative Center (trend hashtag): Türkiye'den 403. VPN veya tarayıcıdan manuel.
  Instagram/X: login/ücretli API (X pay-per-use, okuma 0.005$/post).

PAYLAŞIM (otomatik yükleme bilinçli olarak YOK)
  TikTok Content Posting API: denetimsiz uygulama sadece PRIVATE paylaşır, 24 saatte 5 kullanıcı; audit gerekir.
  Instagram Graph API: business hesap + Meta app; 24 saatte 400 container sınırı.
  YouTube Data API: OAuth + günlük quota.
  Öneri: ilk hafta out/ klasöründen elle yükle, AI etiketini aç (TikTok/IG/YT zorunlu tutuyor, gizlersen erişim kesilir).

> Kural: aracı servis yok (Higgsfield/fal vb.), sadece first-party API. GEMINI_API_KEY → .env

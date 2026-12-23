<div align="center">

# Kapıda Bir Kedi — Mühendislik Vitrini

**Yayın Öncesi (Pre-Release) Mobil Oyun Mühendisliği Portföyü**  
*Godot 4.7.2 (Forward Mobile) · Stilize 3B Mobil Optimizasyon · Python / OpenCV Görsel Boru Hattı*

[🇬🇧 English](README.md) · [🇹🇷 Türkçe](README.tr.md) · [Mimari (EN)](docs/architecture.md) · [Ölçümler (EN)](docs/benchmarks.md) · [Bağımsız Araçlar](#bağımsız-mühendislik-araçları)

![Durum](https://img.shields.io/badge/Durum-Yayın%20Öncesi%20(Google%20Play)-2ea043?style=flat-square)
![Motor](https://img.shields.io/badge/Motor-Godot%204.7.2%20Forward%20Mobile-478cbf?style=flat-square)
![Hedef](https://img.shields.io/badge/Hedef-Android%20%7C%20Galaxy%20A54%2060%20FPS-0f766e?style=flat-square)
![Bütçe](https://img.shields.io/badge/3B%20Bütçe-%E2%89%A4%20200%20Draw%20Calls%20(7%2F7%20Bölge)-d97706?style=flat-square)
![Boru Hattı](https://img.shields.io/badge/Araçlar-Python%20%7C%20OpenCV%20ECC%20%7C%20GDScript-3776ab?style=flat-square)

</div>

> **Repo Kapsamı:** Bu herkese açık vitrin reposu, **Google Play** çıkışına hazırlanan sıcak hikâyeli kedi bakımı ve keşif oyunu **Kapıda Bir Kedi** için geliştirilen mühendislik mimarisini, doğrulanmış performans ölçümlerini ve oyundan bağımsız teknik araçları sergiler. Oyunun tam kaynak kodu, ticari sanat/sprite atlasları, senaryo metinleri ve ses kayıtları ayrı bir özel (private) repoda tutulmaktadır.

---

## Görsel Vitrin

### 1. Stilize 3B Hayvanat Bahçesi — 7/7 Bölge ≤ 200 Draw Calls Bütçesinde
Yedi 3B bölgenin tamamı tek kalıcı `WorldEnvironment` (AgX ton eşleme, özel gökyüzü shader'ı, derinlik sisi, 2-bölmeli yönlü gölge) ve orta segment Android cihazlarda (**Samsung Galaxy A54 / 60 FPS**) akıcı çalışacak `MultiMeshInstance3D` mimarisiyle birleştirildi.

![4 farklı 3B Hayvanat Bahçesi bölgesi vitrini](media/zoo_3d_showcase.webp)

### 2. Mobil 3B Draw Call Optimizasyonu — Önce / Sonra
Ayrı ayrı çizilen 2B bitki ve dekor kartlarının `MultiMeshInstance3D` gruplarına, paylaşılan özel shader'lara ve bölge bazlı mesafe kısıtlamasına taşınmasıyla Meydan sahnesi **758 → 199 Draw Calls (−%73,7)** seviyesine indirildi; güneşli gökyüzü ve kitap resmi sıcaklığı korundu.

![Meydan sahnesi Önce ve Sonra Draw Call kıyası](media/meydan_dc_before_after.webp)

### 3. Modüler 2B Arayüz, Çok Katmanlı Dolap ve Çift Kedi Bakımı
Ortak 9-dilim tema yapısıyla kurulan dikey mobil arayüz; **14 farklı kedi görünüşü** (2 ana kedi + 12 barınak yavrusu) üzerinde **10 poz durumu** ve **denetlenmiş 158 kıyafet/aksesuar parçasını** destekler.

![2B Dolap ve Çift Kedi Besleme Ekranı](media/cozy_2d_wardrobe_feeding.webp)

### 4. Otomatik 10-Poz OpenCV ECC Hizalama ve Görsel QA Denetimi
Her kıyafet/aksesuar katmanı maskeli **OpenCV ECC Affine hizalama**, **CIE-LAB renk kalibrasyonu** ve **beyaz kenar hale sökme** adımlarından geçirilir; ardından pencereli Godot otomatik QA koşumuyla 10 pozda birden doğrulanır.

![10-Poz otomatik kıyafet hizalama QA kanıtı](media/cv_ecc_10pose_qa.webp)

---

## Mühendislik Öne Çıkanları ve Doğrulanmış Ölçümler

### 1. Mobil 3B Optimizasyon (Godot 4.7.2 · Forward Mobile)
- **Katı Draw Call Tavanı:** Hayvanat Bahçesi'ndeki **7/7 bölgenin tamamı** `200 Draw Calls` bütçesi altına indirildi (`123–199 DC` toplam; arayüz hariç `57–139 DC`).
- **43,5 ms Kare Sıçramasının Kök Neden Çözümü:** *Sevgi Köşesi* kapı çıkışındaki `43,49 ms` takılmanın, geçiş anında `WorldEnvironment` ve gölge kipinin değiştirilmesiyle tetiklenen Vulkan shader/pipeline yeniden derlemesinden kaynaklandığı tespit edildi. Tek kalıcı ortam kilidi ve açılışta ertelenmiş `64×64 SubViewport` ön ısıtmasıyla tepe sıçrama **`17,13 ms`** seviyesine (`p95 4,52 ms`) çekildi.
- **Ortak Sanat ve Shader Standardı:** Gökyüzü (`shader_type sky`), doğrusal uzayda 3 tonlu ağaç çeşitliliği (`INSTANCE_CUSTOM.y`), boyalı yüzey ve stilize su tek ortak katmanda toplandı.

| 3B Bölge | Başlangıç DC | Optimize Ort. DC | Arayüz Hariç DC | Düşüş | Masaüstü %95 Kare* |
|---|---:|---:|---:|---:|---:|
| **Meydan** | 758 → 607 | **199,00** | 139 | **−%73,7** | 4,55 ms |
| **Ördek Göleti** | 418,27 | **178,00** | 118 | **−%57,4** | 4,54 ms |
| **Maymun Ormanı** | 320,45 | **158,40–163,00** | 94–98 | **−%50,6** | 2,15 ms |
| **Sevgi Köşesi** | 173,76 | **170,03–173,55** | 103–111 | Sıçrama **−%60,6** | 3,96 ms |
| **Kelebek Bahçesi** | 177,31 | **145,00–149,89** | 80–89 | **−%18,2** | 2,21 ms |
| **Penguen Tüneli** *(Giriş / İç)* | 191 / 185 | **148,00 / 146,00** | 83 / 81 | **−%22,5 / −%21,1** | — *(60 Hz tavanı)* |
| **Bağlantı Yolları & 6 Kapı** | 112 (2B) | **123,26** (3B) | 57 | Bütçe içi | 6,50 ms |

*\*Ölçümler pencereli Godot 4.7.2 Forward Mobile (`1152×648`, iç ölçek `960×540`, VSync kapalı) üzerinde RTX 4060 Laptop GPU'da, Galaxy A54 için belirlenen `≤ 200 Draw Calls` mobil bütçesi doğrultusunda alındı. Ayrıntılı dalga kayıtları için [docs/benchmarks.md](docs/benchmarks.md).*

### 2. Python + OpenCV Görüntü İşleme Boru Hattı
- **Maskeli Kabadan İnceye ECC Affine Hizalama:** Hedef kıyafet ROI bölgesini maskeleyerek `cv2.findTransformECC`'nin yalnızca değişmeyen karakter noktalarına kilitlenmesini sağlar (**`0.997+` korelasyon**).
- **CIE-LAB Renk Kalibrasyonu:** Değişmeyen referans piksellerinde kanal ortalama/standart sapmasını eşitleyerek ton kayması kaynaklı kürk sızıntılarını engeller.
- **Kapalı Beyaz Cep Temizliği ve Kenar Hale Sökme:** Bacak/kuyruk arasındaki kapalı beyaz cepleri referans alfa maskesiyle temizler; yarı saydam kenarlardaki beyaz arka plan halesini unpremultiply işlemiyle giderir.
- **Otomatik Kalite Denetimi:** **158 parça × 14 kedi görünüşü** pencereli Godot kanıt sayfaları ve koyu zemin izole alfa panolarıyla denetlendi.

### 3. Çok Katmanlı 2B Giydirme, Yerelleştirme ve Ses Hattı
- **Katman Mimarisi:** `şapka`, `kulak`, `gözlük`, `boyun`, `üst` ve `pati` yuvalarını 14 kedi ve 10 poz (`dolap`, `bekle`, `kırp`, `mutlu`, 4 kare yürüyüş, 2 arka görünüm) boyunca yönetir.
- **Hikâye Seslendirmesi:** **27/27 mono OGG** Türkçe seslendirme kaydı ve `.po` çoklu dil altyapısı (`tr` / `en`) entegre edildi.

---

## Bağımsız Mühendislik Araçları

Bu repoda oyunun ticari verilerinden tamamen arındırılmış, tek başına çalıştırılabilir **2 temiz mühendislik aracı** yer alır:

| Araç | Teknoloji | Neyi Gösterir? |
|---|---|---|
| [`tools/python_cv_ecc_pipeline/`](tools/python_cv_ecc_pipeline/) | Python 3, OpenCV, NumPy, SciPy, Pillow | Maskeli kabadan inceye **ECC Affine hizalama**, **CIE-LAB renk kalibrasyonu**, kapalı beyaz cep temizliği, **kenar hale sökme**, koyu zemin alfa denetimi ve sentetik doğrulama testi (`test_synthetic.py`). |
| [`tools/godot_mobile_benchmark/`](tools/godot_mobile_benchmark/) | Godot 4.x GDScript (`SceneTree`) | **Forward Mobile** sahneleri için ortalama/tepe Draw Calls, HUD hariç DC, ortalama/%95/tepe kare süresi (ms), FPS, opsiyonel ekran görüntüsü, JSON/Markdown rapor ve bütçe doğrulama şablonu. |

---

## Yol Haritası

- [x] Çekirdek kedi bakım döngüsü (besleme, pişirme, banyo, günlük görevler, kalıcı kayıt)
- [x] 14 kedi görünüşü ve 158 denetlenmiş parçalık çok katmanlı 2B dolap sistemi
- [x] 27/27 Türkçe hikâye seslendirmesi (mono OGG)
- [x] 7/7 Stilize 3B Hayvanat Bahçesi bölgesi (≤ 200 Draw Calls)
- [ ] Tüm 7 bölgede son çok açılı 3B gezinme ve canlı culling doğrulaması
- [ ] Opsiyonel 3B hayvan yükseltmeleri (`maymun.glb`, `penguen.glb` kancaları hazır)
- [ ] Google Play Kapalı Test ve Yayın Çıkışı

---

## Lisans ve Haklar

- `tools/` ve `docs/` altındaki **bağımsız araçlar ve teknik dokümanlar** [MIT Lisansı](LICENSE) ile paylaşılmıştır.
- `media/` altındaki **oyun adı, ekran görüntüleri, görsel sanat ve karakter tasarımları** © Hüseyin Aytekin — Tüm Hakları Saklıdır.

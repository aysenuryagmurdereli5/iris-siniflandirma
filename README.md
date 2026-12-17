# Iris Sınıflandırma — Django Web Uygulaması

Iris çiçeğinin dört ölçümüne (sepal/petal uzunluk ve genişlik) bakarak türünü
(setosa, versicolor, virginica) tahmin eden Django uygulaması. 5 kişilik ekip projesidir.

## Kurulum

```bash
python -m venv venv
venv\Scripts\activate          # Mac/Linux: source venv/bin/activate
pip install -r requirements.txt

cd src
python manage.py migrate
python manage.py seed_demo --users   # roller, istasyonlar, 150 iris kaydı, demo kullanıcılar, ML modelleri
python manage.py createsuperuser     # admin paneli için (isteğe bağlı)
python manage.py runserver
```

Tarayıcıda `http://127.0.0.1:8000/` açılır. `seed_demo --users` ile gelen demo kullanıcılar:

| Kullanıcı | Rol    | Parola       |
|-----------|--------|--------------|
| yazar     | Writer | Demo12345!   |
| okur      | Reader | Demo12345!   |

Şifre sıfırlama e-postası gerçek mail yerine **terminale** yazdırılır.

## Özellikler ve ödev kriterleri

| Kriter | Nerede |
|--------|--------|
| Ana veri modeli, SQLite | `IrisSample`, `BotanicalLocation`, `PredictionHistory` — `iris_app/models.py` |
| İlişkiler | `IrisSample.location` → `BotanicalLocation` (ForeignKey); `PredictionHistory` → `IrisSample` |
| CRUD sayfaları | `iris_app/views.py`, adresler `/iris/...` |
| Şablon kullanımı | `iris_app/templates/` (değişken, `if/for/url/extends` etiketleri, `date/default/length` filtreleri) |
| Kimlik doğrulama | kayıt, giriş, çıkış, şifre sıfırlama: `/register/`, `/login/`, `/logout/`, `/password-reset/` |
| Yetkilendirme | **Writer**: ekle/düzenle/sil/CSV içe aktar. **Reader**: listele, ara, detay, CSV dışa aktar, tahmin |
| Arama | `/iris/` — metin, tür, istasyon ve 4 ölçüm için min/max; hepsi birlikte (AND) uygulanır |
| İçe / dışa aktarma | `/iris/csv/ice-aktar/`, `/iris/csv/disa-aktar/` (örnek: `src/sample_data/`) |
| HTML ve CSS | harici `static/iris_app/css/style.css`, Bootstrap yok; sayfalar W3C doğrulamasından geçer |
| Admin paneli | `/admin/` — üç model de kayıtlı |
| **Bonus: REST API** | Django REST Framework, `/api/` (aşağıda) |
| **Bonus: Makine öğrenmesi** | `/iris/tahmin/` — KNN, Decision Tree, Random Forest; seçilen algoritma kullanılır |

## Makine öğrenmesi sayfası

`/iris/tahmin/` sayfasında 4 ölçüm girilir ve **algoritma seçilir**. Seçilen algoritmanın tahmini ve
güven oranı gösterilir; karşılaştırma için üç algoritmanın sonucu, ortak karar ve doğruluk oranları
(test + 5-kat çapraz doğrulama) da listelenir. Her tahmin, seçilen algoritmayla birlikte geçmişe kaydedilir.

Modelleri elle eğitmek ve veri analizini görmek için: `python manage.py train_models`

## REST API

Oturum açmış kullanıcılar kullanır (tarayıcıda giriş yapmak yeterli). Okumak herkese açık, değiştirmek yalnızca Writer'a.

| Adres | Yöntem | Açıklama |
|-------|--------|----------|
| `/api/samples/` | GET, POST | Liste (web'deki arama parametreleriyle) / yeni kayıt |
| `/api/samples/<id>/` | GET, PUT, PATCH, DELETE | Tek kayıt |
| `/api/samples/<id>/predict/` | POST | Kayıtlı çiçeği tahmin et, gövde: `{"algorithm": "knn"}` |
| `/api/predict/` | POST | 4 ölçümle tahmin: `{"sepal_length":5.1,"sepal_width":3.5,"petal_length":1.4,"petal_width":0.2,"algorithm":"knn"}` |
| `/api/predictions/` | GET | Tahmin geçmişi (herkes kendisininkini görür) |
| `/api/models/` | GET | Algoritmaların doğruluk oranları |

`algorithm` değerleri: `knn`, `decision_tree`, `random_forest`.

## Testler

```bash
cd src
python manage.py test
```

## Proje yapısı

```
src/
  config/          proje ayarları ve ana URL'ler
  iris_app/
    models.py      veri modelleri
    views.py       CRUD, CSV, kayıt/rol işlemleri
    forms.py       formlar, arama/filtre
    csv_utils.py   CSV içe/dışa aktarma
    ml.py          model eğitimi ve tahmin
    predict_views.py  tahmin sayfası
    api_views.py, serializers.py, api_urls.py   REST API
    context_processors.py   şablonlarda {{ is_writer }}
    management/commands/    train_models, seed_demo
    templates/, static/     arayüz
  sample_data/     iris.csv, hatali.csv (hata denemesi için)
```

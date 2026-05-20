# ============================================================
# 1. KÜTÜPHANE İMPORTLARI
# ============================================================
import matplotlib
matplotlib.use('Agg')
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import re
import warnings

from nltk.corpus import stopwords
from nltk.stem.porter import PorterStemmer

from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
from sklearn.model_selection import train_test_split, GridSearchCV
from sklearn.naive_bayes import MultinomialNB
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    confusion_matrix, ConfusionMatrixDisplay, roc_curve, auc, classification_report
)

warnings.filterwarnings('ignore')
sns.set_theme(style='whitegrid')
plt.rcParams['figure.dpi'] = 120
import os
os.makedirs('grafikler', exist_ok=True)
print('Kütüphaneler başarıyla yüklendi.')

# ============================================================
# 2. VERİ YÜKLEME VE KEŞİF
# ============================================================
df = pd.read_csv('data/spam.csv', encoding='latin-1')
df = df[['v1', 'v2']].copy()
df.columns = ['label', 'text']

print(f'Toplam kayıt: {len(df)}')
print(f'Sütunlar: {df.columns.tolist()}')
print(f'\nSınıf dağılımı:')
print(df['label'].value_counts())
print(f'\nEksik veri:\n{df.isnull().sum()}')

# Label encoding: ham -> 0, spam -> 1
df['label_enc'] = df['label'].map({'ham': 0, 'spam': 1})

print(f'\nİlk 5 örnek:')
df.head()

# Sınıf dağılımı görselleştirmesi
fig, axes = plt.subplots(1, 2, figsize=(12, 4))

ax1 = axes[0]
counts = df['label'].value_counts()
bars = ax1.bar(counts.index, counts.values, color=['#2ecc71', '#e74c3c'], edgecolor='black')
ax1.bar_label(bars, labels=[f'{v}\n({v/len(df)*100:.1f}%)' for v in counts.values])
ax1.set_title('Sınıf Dağılımı')
ax1.set_ylabel('Mesaj Sayısı')
ax1.set_xlabel('Sınıf')

ax2 = axes[1]
wedges, texts, autotexts = ax2.pie(
    counts.values, labels=counts.index, autopct='%1.1f%%',
    colors=['#2ecc71', '#e74c3c'], startangle=90, explode=(0, 0.05)
)
ax2.set_title('Sınıf Dağılımı (Pasta Grafiği)')

plt.tight_layout()
plt.savefig('grafikler/sinif_dagilimi.png', bbox_inches='tight')
plt.close()

# Mesaj uzunluğu analizi
df['msg_len'] = df['text'].apply(len)
df['word_count'] = df['text'].apply(lambda x: len(x.split()))

fig, axes = plt.subplots(1, 2, figsize=(14, 4))

for i, col in enumerate(['msg_len', 'word_count']):
    ax = axes[i]
    for label, color in zip(['ham', 'spam'], ['#2ecc71', '#e74c3c']):
        subset = df[df['label'] == label][col]
        ax.hist(subset, bins=50, alpha=0.6, label=label, color=color, density=True)
    ax.set_xlabel('Karakter Sayısı' if col == 'msg_len' else 'Kelime Sayısı')
    ax.set_ylabel('Yoğunluk')
    ax.set_title(f'{'Karakter' if col == 'msg_len' else 'Kelime'} Uzunluğu Dağılımı')
    ax.legend()

plt.tight_layout()
plt.savefig('grafikler/mesaj_uzunluk_dagilimi.png', bbox_inches='tight')
plt.close()

print('\nMesaj uzunluğu istatistikleri:')
print(df.groupby('label')['msg_len'].describe().round(1))

# ============================================================
# 3. VERİ ÖN İŞLEME - İKİ YÖNTEM KARŞILAŞTIRMASI
# ============================================================

stop_words = set(stopwords.words('english'))
stemmer = PorterStemmer()

def preprocess_a(text):
    """Yöntem A: Küçük harf + noktalama/sayı temizliği"""
    text = text.lower()
    text = re.sub(r'[^a-zA-Z\s]', '', text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text

def preprocess_b(text):
    """Yöntem B: A + stop words kaldırma + stemming"""
    text = text.lower()
    text = re.sub(r'[^a-zA-Z\s]', '', text)
    words = text.split()
    words = [w for w in words if w not in stop_words and len(w) > 2]
    words = [stemmer.stem(w) for w in words]
    return ' '.join(words)

# Her iki yöntemi uygula
df['text_a'] = df['text'].apply(preprocess_a)
df['text_b'] = df['text'].apply(preprocess_b)

print('Yöntem A (temizlik) örnek:')
print(df['text_a'].iloc[2])
print('\nYöntem B (temizlik + stop words + stemming) örnek:')
print(df['text_b'].iloc[2])

# İki yöntemi model performansıyla karşılaştırmak için yardımcı fonksiyon
def evaluate_preprocessing(text_column):
    cv = CountVectorizer(max_features=5000)
    X = cv.fit_transform(text_column).toarray()
    X_train, X_test, y_train, y_test = train_test_split(
        X, df['label_enc'], test_size=0.2, random_state=42, stratify=df['label_enc']
    )
    
    models = {
        'Naive Bayes': MultinomialNB(),
        'Logistic Regression': LogisticRegression(max_iter=1000, random_state=42),
        'SVM': LinearSVC(max_iter=10000, random_state=42),
        'Random Forest': RandomForestClassifier(n_estimators=100, random_state=42)
    }
    
    results = []
    for name, model in models.items():
        model.fit(X_train, y_train)
        y_pred = model.predict(X_test)
        results.append({
            'Model': name,
            'Accuracy': accuracy_score(y_test, y_pred),
            'Precision': precision_score(y_test, y_pred),
            'Recall': recall_score(y_test, y_pred),
            'F1-Score': f1_score(y_test, y_pred)
        })
    return pd.DataFrame(results)

print('\n=== YÖNTEM A (Sadece temizlik) ===')
results_a = evaluate_preprocessing(df['text_a'])
print(results_a.to_string(index=False))

print('\n=== YÖNTEM B (Temizlik + Stop Words + Stemming) ===')
results_b = evaluate_preprocessing(df['text_b'])
print(results_b.to_string(index=False))

# Preprocessing karşılaştırma grafiği
fig, axes = plt.subplots(1, 2, figsize=(14, 5))

for ax, (results, yontem) in zip(axes, [(results_a, 'A: Temizlik'), (results_b, 'B: Temizlik+Stop+Stem')]):
    x = np.arange(len(results))
    width = 0.2
    metrics = ['Accuracy', 'Precision', 'Recall', 'F1-Score']
    colors = ['#3498db', '#2ecc71', '#f39c12', '#e74c3c']
    
    for i, metric in enumerate(metrics):
        ax.bar(x + i * width, results[metric], width, label=metric, color=colors[i])
    
    ax.set_xticks(x + width * 1.5)
    ax.set_xticklabels(results['Model'], rotation=45, ha='right')
    ax.set_ylim(0.75, 1.0)
    ax.set_ylabel('Skor')
    ax.set_title(f'Yöntem {yontem}')
    ax.legend(loc='lower right')

plt.suptitle('Ön İşleme Yöntemleri Karşılaştırması', fontsize=14)
plt.tight_layout()
plt.savefig('grafikler/preprocessing_karsilastirma.png', bbox_inches='tight')
plt.close()

# Karşılaştırma tablosu
print('\n=== ÖN İŞLEME YÖNTEM KARŞILAŞTIRMASI ===')
comparison = results_a.merge(results_b, on='Model', suffixes=('_A', '_B'))
for metric in ['Accuracy', 'Precision', 'Recall', 'F1-Score']:
    comparison[f'{metric}_Fark'] = comparison[f'{metric}_B'] - comparison[f'{metric}_A']
print(comparison.round(4).to_string(index=False))

# ============================================================
# 4. FEATURE EXTRACTION KARŞILAŞTIRMASI
# ============================================================
def evaluate_vectorizer(text_column, vectorizer, vec_name):
    X = vectorizer.fit_transform(text_column)
    X_train, X_test, y_train, y_test = train_test_split(
        X, df['label_enc'], test_size=0.2, random_state=42, stratify=df['label_enc']
    )
    
    models = {
        'Naive Bayes': MultinomialNB(),
        'Logistic Regression': LogisticRegression(max_iter=1000, random_state=42),
        'SVM': LinearSVC(max_iter=10000, random_state=42),
        'Random Forest': RandomForestClassifier(n_estimators=100, random_state=42)
    }
    
    results = []
    for name, model in models.items():
        model.fit(X_train, y_train)
        y_pred = model.predict(X_test)
        results.append({
            'Model': name,
            'Accuracy': accuracy_score(y_test, y_pred),
            'Precision': precision_score(y_test, y_pred),
            'Recall': recall_score(y_test, y_pred),
            'F1-Score': f1_score(y_test, y_pred)
        })
    return pd.DataFrame(results)

print('=== CountVectorizer ===')
cv = CountVectorizer(max_features=5000)
results_cv = evaluate_vectorizer(df['text_a'], cv, 'CountVectorizer')
print(results_cv.to_string(index=False))

print('\n=== TF-IDF Vectorizer ===')
tfidf = TfidfVectorizer(max_features=5000)
results_tfidf = evaluate_vectorizer(df['text_a'], tfidf, 'TF-IDF')
print(results_tfidf.to_string(index=False))

# Feature extraction karşılaştırma grafiği
fig, axes = plt.subplots(1, 2, figsize=(14, 5))

for ax, (results, vec_name) in enumerate([(results_cv, 'CountVectorizer'), (results_tfidf, 'TF-IDF')]):
    ax = axes[ax]
    x = np.arange(len(results))
    width = 0.2
    metrics = ['Accuracy', 'Precision', 'Recall', 'F1-Score']
    colors = ['#3498db', '#2ecc71', '#f39c12', '#e74c3c']
    
    for i, metric in enumerate(metrics):
        ax.bar(x + i * width, results[metric], width, label=metric, color=colors[i])
    
    ax.set_xticks(x + width * 1.5)
    ax.set_xticklabels(results['Model'], rotation=45, ha='right')
    ax.set_ylim(0.75, 1.0)
    ax.set_ylabel('Skor')
    ax.set_title(vec_name)
    ax.legend(loc='lower right')

plt.suptitle('Feature Extraction Yöntemleri Karşılaştırması', fontsize=14)
plt.tight_layout()
plt.savefig('grafikler/feature_extraction_karsilastirma.png', bbox_inches='tight')
plt.close()

# ============================================================
# 5. MODELLERİN DETAYLI KARŞILAŞTIRMASI
# ============================================================
# En iyi preprocessing + vectorizer kombinasyonunu kullan
# (Yöntem A + TF-IDF veya hangisi daha iyiyse)

print('En iyi yöntem ile modellerin detaylı karşılaştırması:')

vectorizer = TfidfVectorizer(max_features=5000)
X = vectorizer.fit_transform(df['text_a'])
X_train, X_test, y_train, y_test = train_test_split(
    X, df['label_enc'], test_size=0.2, random_state=42, stratify=df['label_enc']
)

models = {
    'Naive Bayes': MultinomialNB(),
    'Logistic Regression': LogisticRegression(max_iter=1000, random_state=42),
    'SVM (LinearSVC)': LinearSVC(max_iter=10000, random_state=42),
    'Random Forest': RandomForestClassifier(n_estimators=100, random_state=42)
}

all_results = []
best_model = None
best_f1 = 0

for name, model in models.items():
    model.fit(X_train, y_train)
    y_pred = model.predict(X_test)
    y_prob = model.decision_function(X_test) if hasattr(model, 'decision_function') else (
        model.predict_proba(X_test)[:, 1] if hasattr(model, 'predict_proba') else None
    )
    
    acc = accuracy_score(y_test, y_pred)
    prec = precision_score(y_test, y_pred)
    rec = recall_score(y_test, y_pred)
    f1 = f1_score(y_test, y_pred)
    
    all_results.append({
        'Model': name,
        'Accuracy': round(acc, 4),
        'Precision': round(prec, 4),
        'Recall': round(rec, 4),
        'F1-Score': round(f1, 4)
    })
    
    if f1 > best_f1:
        best_f1 = f1
        best_model = name
    
    print(f'\n{name}:')
    print(f'  Accuracy : {acc:.4f}')
    print(f'  Precision: {prec:.4f}')
    print(f'  Recall   : {rec:.4f}')
    print(f'  F1-Score : {f1:.4f}')

results_df = pd.DataFrame(all_results)
print(f'\nEn iyi model (F1-Score): {best_model} ({best_f1:.4f})')

# ============================================================
# 5b. CONFUSION MATRIX (Tüm modeller)
# ============================================================
fig, axes = plt.subplots(2, 2, figsize=(10, 8))
axes = axes.flatten()

for ax, (name, model) in zip(axes, models.items()):
    y_pred = model.predict(X_test)
    cm = confusion_matrix(y_test, y_pred)
    disp = ConfusionMatrixDisplay(cm, display_labels=['Ham', 'Spam'])
    disp.plot(ax=ax, cmap='Blues', colorbar=False)
    ax.set_title(f'{name}')

plt.suptitle('Confusion Matrix - Tüm Modeller', fontsize=14)
plt.tight_layout()
plt.savefig('grafikler/confusion_matrices.png', bbox_inches='tight')
plt.close()

# ============================================================
# 5c. ROC EĞRİLERİ
# ============================================================
fig, ax = plt.subplots(figsize=(8, 6))

for name, model in models.items():
    if hasattr(model, 'decision_function'):
        y_score = model.decision_function(X_test)
    elif hasattr(model, 'predict_proba'):
        y_score = model.predict_proba(X_test)[:, 1]
    else:
        continue
    
    fpr, tpr, _ = roc_curve(y_test, y_score)
    roc_auc = auc(fpr, tpr)
    ax.plot(fpr, tpr, lw=2, label=f'{name} (AUC = {roc_auc:.3f})')

ax.plot([0, 1], [0, 1], 'k--', lw=1, label='Random')
ax.set_xlim([0.0, 1.0])
ax.set_ylim([0.0, 1.05])
ax.set_xlabel('False Positive Rate')
ax.set_ylabel('True Positive Rate')
ax.set_title('ROC Eğrileri Karşılaştırması')
ax.legend(loc='lower right')
plt.savefig('grafikler/roc_curves.png', bbox_inches='tight')
plt.close()

# ============================================================
# 5d. MODEL KARŞILAŞTIRMA GRAFİĞİ
# ============================================================
fig, ax = plt.subplots(figsize=(10, 5))

x = np.arange(len(results_df))
width = 0.2
metrics = ['Accuracy', 'Precision', 'Recall', 'F1-Score']
colors = ['#3498db', '#2ecc71', '#f39c12', '#e74c3c']

for i, metric in enumerate(metrics):
    bars = ax.bar(x + i * width, results_df[metric], width, label=metric, color=colors[i], edgecolor='black')

ax.set_xlabel('Model')
ax.set_ylabel('Skor')
ax.set_title('Model Performans Karşılaştırması')
ax.set_xticks(x + width * 1.5)
ax.set_xticklabels(results_df['Model'])
ax.set_ylim(0.7, 1.0)
ax.legend(loc='lower right')

for i in range(len(results_df)):
    for j, metric in enumerate(metrics):
        ax.text(i + j * width, results_df[metric].iloc[i] + 0.003,
                f'{results_df[metric].iloc[i]:.3f}', ha='center', va='bottom', fontsize=8)

plt.tight_layout()
plt.savefig('grafikler/model_karsilastirma.png', bbox_inches='tight')
plt.close()

# ============================================================
# 6. PARAMETRE ANALİZİ - Logistic Regression C Değeri
# ============================================================
C_values = [0.001, 0.01, 0.1, 1, 10, 100]

param_results = []
for C in C_values:
    lr = LogisticRegression(C=C, max_iter=2000, random_state=42)
    lr.fit(X_train, y_train)
    y_pred = lr.predict(X_test)
    param_results.append({
        'C': C,
        'Accuracy': accuracy_score(y_test, y_pred),
        'Precision': precision_score(y_test, y_pred),
        'Recall': recall_score(y_test, y_pred),
        'F1-Score': f1_score(y_test, y_pred)
    })

param_df = pd.DataFrame(param_results)
print('=== Logistic Regression - C Parametre Analizi ===')
print(param_df.to_string(index=False))

# Parametre analizi grafiği
fig, ax = plt.subplots(figsize=(10, 5))

metrics = ['Accuracy', 'Precision', 'Recall', 'F1-Score']
colors = ['#3498db', '#2ecc71', '#f39c12', '#e74c3c']
markers = ['o', 's', 'D', '^']

for i, metric in enumerate(metrics):
    ax.plot(param_df['C'], param_df[metric], marker=markers[i], color=colors[i],
            linewidth=2, markersize=8, label=metric)

ax.set_xscale('log')
ax.set_xlabel('C (Düzenlileştirme Katsayısı)')
ax.set_ylabel('Skor')
ax.set_title('Logistic Regression - C Parametre Analizi')
ax.set_xticks(C_values)
ax.get_xaxis().set_major_formatter(plt.ScalarFormatter())
ax.legend(loc='best')
ax.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig('grafikler/parametre_analizi.png', bbox_inches='tight')
plt.close()

# ============================================================
# 7. PERFORMANS TABLOSU (Rapor için)
# ============================================================
print('\n' + '='*70)
print('PERFORMANS TABLOSU')
print('='*70)
print(f'{"Model":<25} {"Accuracy":<12} {"Precision":<12} {"Recall":<12} {"F1-Score":<12}')
print('-'*70)
for _, row in results_df.iterrows():
    print(f'{row["Model"]:<25} {row["Accuracy"]:<12.4f} {row["Precision"]:<12.4f} {row["Recall"]:<12.4f} {row["F1-Score"]:<12.4f}')
print('='*70)

print('\n' + '='*70)
print('PARAMETRE ANALİZİ TABLOSU (Logistic Regression - C Değeri)')
print('='*70)
print(f'{"C":<12} {"Accuracy":<12} {"Precision":<12} {"Recall":<12} {"F1-Score":<12}')
print('-'*52)
for _, row in param_df.iterrows():
    print(f'{row["C"]:<12} {row["Accuracy"]:<12.4f} {row["Precision"]:<12.4f} {row["Recall"]:<12.4f} {row["F1-Score"]:<12.4f}')
print('='*52)

print('\n' + '='*70)
print('ÖN İŞLEME KARŞILAŞTIRMA TABLOSU (TF-IDF ile)')
print('='*70)
prep_compare = results_a.merge(results_b, on='Model', suffixes=('_YöntemA', '_YöntemB'))
print(prep_compare.round(4).to_string(index=False))

# ============================================================
# 8. SONUÇ ÖZETİ
# ============================================================
print('='*60)
print('SONUÇ ÖZETİ')
print('='*60)
print(f'\nVeri Seti: SMS Spam Collection (UCI)')
print(f'Toplam Örnek: {len(df)}')
print(f'Sınıflar: Ham ({len(df[df["label"]=="ham"])}), Spam ({len(df[df["label"]=="spam"])})')
print(f'\nEn İyi Model: {best_model}')
print(f'En Yüksek F1-Score: {best_f1:.4f}')
print(f'\nModellerin F1-Score Sıralaması:')
sorted_results = results_df.sort_values('F1-Score', ascending=False)
for i, (_, row) in enumerate(sorted_results.iterrows(), 1):
    print(f'  {i}. {row["Model"]:<25} F1: {row["F1-Score"]:.4f}')

print(f'\nTüm grafikler "grafikler/" klasörüne kaydedildi.')

# Oluşturulan grafik dosyalarını listele
print('Grafik dosyaları:')
for f in sorted(os.listdir('grafikler')):
    print(f'  - {f}')

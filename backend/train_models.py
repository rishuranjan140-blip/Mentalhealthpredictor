import pandas as pd
import numpy as np
import os
import joblib
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.cluster import KMeans, DBSCAN
from sklearn.neighbors import KNeighborsClassifier
from scipy.cluster.hierarchy import fcluster, linkage

def train_and_save():
    os.makedirs('models', exist_ok=True)
    df = pd.read_csv('../balanced_1000_dataset.csv')
    
    # Basic cleaning
    df = df.rename(columns={
        'Gender?': 'Gender',
        'Age?': 'Age',
        'Department?': 'Branch'
    })
    
    df = df.drop(columns=["Timestamp", "If you consent to participate please click 'I agree to participate '."], errors='ignore')
    
    # Store encoders to handle user input properly later
    joblib.dump(['Male', 'Female', 'Other'], 'models/gender_classes.pkl') # Simplification mapping
    
    # Since the simple backend will just expect numeric data, we map strings to ints
    le_gender = LabelEncoder()
    if 'Gender' in df.columns:
        df['Gender'] = le_gender.fit_transform(df['Gender'])
        
    le_branch = LabelEncoder()
    if 'Branch' in df.columns:
        df['Branch'] = le_branch.fit_transform(df['Branch'])
        
    mapping = {
        "Not at all": 0,
        "Several days": 1,
        "More than half the days": 2,
        "Nearly every day": 3,
        "No": 0,
        "Yes": 3
    }
    df = df.replace(mapping)
    df = df.drop(columns=[col for col in df.columns if "suggestions" in col.lower()], errors='ignore')
    
    # Fill remaining missing with column means
    numeric_cols = df.select_dtypes(include=np.number).columns
    df[numeric_cols] = df[numeric_cols].fillna(df[numeric_cols].mean())
    df_cleaned = df[numeric_cols]
    
    joblib.dump(list(numeric_cols), 'models/features.pkl')
    
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(df_cleaned)
    joblib.dump(scaler, 'models/scaler.pkl')
    
    # 1. KMeans
    kmeans = KMeans(n_clusters=4, random_state=42)
    clusters_km = kmeans.fit_predict(X_scaled)
    df_cleaned['Cluster_KMeans'] = clusters_km
    # Sort clusters by severity (mean of all inputs)
    cluster_means_km = df_cleaned.groupby('Cluster_KMeans').mean().mean(axis=1)
    km_mapper = {c: i for i, c in enumerate(cluster_means_km.sort_values().index)} # 0: Low, 1: Mild, 2: Moderate, 3: High
    y_km = df_cleaned['Cluster_KMeans'].map(km_mapper)
    
    # Train KNN to predict KM clusters
    knn_km = KNeighborsClassifier(n_neighbors=5)
    knn_km.fit(X_scaled, y_km)
    joblib.dump(knn_km, 'models/model_kmeans_knn.pkl')

    # 2. Hierarchical
    df_cleaned = df_cleaned.drop(columns=['Cluster_KMeans'])
    Z = linkage(X_scaled, method='ward')
    clusters_hier = fcluster(Z, t=4, criterion='maxclust')
    df_cleaned['Cluster_Hier'] = clusters_hier
    cluster_means_hier = df_cleaned.groupby('Cluster_Hier').mean().mean(axis=1)
    hier_mapper = {c: i for i, c in enumerate(cluster_means_hier.sort_values().index)}
    y_hier = df_cleaned['Cluster_Hier'].map(hier_mapper)

    # Train KNN to predict Hier clusters
    knn_hier = KNeighborsClassifier(n_neighbors=5)
    knn_hier.fit(X_scaled, y_hier)
    joblib.dump(knn_hier, 'models/model_hierarchical_knn.pkl')

    # 3. DBSCAN
    df_cleaned = df_cleaned.drop(columns=['Cluster_Hier'])
    dbscan = DBSCAN(eps=1.5, min_samples=5)
    clusters_db = dbscan.fit_predict(X_scaled)
    df_cleaned['Cluster_DBSCAN'] = clusters_db
    valid_mask = clusters_db != -1
    
    if valid_mask.sum() > 0:
        cluster_means_db = df_cleaned[valid_mask].groupby('Cluster_DBSCAN').mean().mean(axis=1)
        db_mapper = {c: i for i, c in enumerate(cluster_means_db.sort_values().index)}
    else:
        db_mapper = {}
        
    def map_db(x):
        return db_mapper.get(x, 1) # Assign outliers to 'Mild' locally
        
    y_db = df_cleaned['Cluster_DBSCAN'].apply(map_db)
    
    # Train KNN to predict DBSCAN clusters
    knn_db = KNeighborsClassifier(n_neighbors=5)
    knn_db.fit(X_scaled, y_db)
    joblib.dump(knn_db, 'models/model_dbscan_knn.pkl')
    
    print("Models trained and exported successfully!")

if __name__ == '__main__':
    train_and_save()

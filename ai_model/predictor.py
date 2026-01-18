"""
AI Model for Arrhythmia Detection
This module provides arrhythmia prediction using machine learning
"""
import numpy as np
from sklearn.preprocessing import StandardScaler
import pickle
import os
import json

class ArrhythmiaPredictor:
    """
    Arrhythmia detection predictor using machine learning
    For production, this would load a trained model (CNN, LSTM, or Transformer)
    """
    
    def __init__(self):
        self.model = None
        self.scaler = StandardScaler()
        self.arrhythmia_types = [
            'Normal Sinus Rhythm',
            'Atrial Fibrillation (AFib)',
            'Atrial Flutter',
            'Ventricular Tachycardia (VT)',
            'Supraventricular Tachycardia (SVT)',
            'Premature Ventricular Contraction (PVC)',
            'Bradycardia',
            'Tachycardia'
        ]
        self.load_model()
    
    def load_model(self):
        """Load the trained model (placeholder for actual model)"""
        model_path = 'ai_model/trained_model.pkl'
        
        if os.path.exists(model_path):
            try:
                with open(model_path, 'rb') as f:
                    self.model = pickle.load(f)
            except Exception as e:
                print(f"Error loading model: {e}. Using rule-based fallback.")
                self.model = None
        else:
            print("Model file not found. Using rule-based prediction.")
            self.model = None
    
    def extract_features(self, ecg_signal):
        """Extract features from ECG signal"""
        if not ecg_signal or len(ecg_signal) == 0:
            return None
        
        ecg_array = np.array(ecg_signal)
        
        features = {
            'mean': np.mean(ecg_array),
            'std': np.std(ecg_array),
            'min': np.min(ecg_array),
            'max': np.max(ecg_array),
            'range': np.max(ecg_array) - np.min(ecg_array),
            'median': np.median(ecg_array),
            'q25': np.percentile(ecg_array, 25),
            'q75': np.percentile(ecg_array, 75),
            'skewness': self._calculate_skewness(ecg_array),
            'kurtosis': self._calculate_kurtosis(ecg_array),
            'rms': np.sqrt(np.mean(ecg_array**2)),
            'zero_crossings': self._count_zero_crossings(ecg_array)
        }
        
        return features
    
    def _calculate_skewness(self, data):
        """Calculate skewness"""
        mean = np.mean(data)
        std = np.std(data)
        if std == 0:
            return 0
        return np.mean(((data - mean) / std) ** 3)
    
    def _calculate_kurtosis(self, data):
        """Calculate kurtosis"""
        mean = np.mean(data)
        std = np.std(data)
        if std == 0:
            return 0
        return np.mean(((data - mean) / std) ** 4) - 3
    
    def _count_zero_crossings(self, data):
        """Count zero crossings"""
        return len(np.where(np.diff(np.signbit(data)))[0])
    
    def predict_with_model(self, ecg_signal):
        """Predict using trained ML model"""
        if self.model is None:
            return None
        
        features = self.extract_features(ecg_signal)
        if features is None:
            return None
        
        # Convert features to array (adjust based on your model's expected input)
        feature_array = np.array([
            features['mean'], features['std'], features['min'], features['max'],
            features['range'], features['median'], features['q25'], features['q75'],
            features['skewness'], features['kurtosis'], features['rms'], features['zero_crossings']
        ]).reshape(1, -1)
        
        try:
            # Predict using model
            prediction = self.model.predict(feature_array)[0]
            probabilities = self.model.predict_proba(feature_array)[0] if hasattr(self.model, 'predict_proba') else None
            
            return {
                'prediction': prediction,
                'probabilities': probabilities.tolist() if probabilities is not None else None
            }
        except Exception as e:
            print(f"Model prediction error: {e}")
            return None
    
    def predict_with_rules(self, ecg_signal, heart_rate=None):
        """Rule-based prediction (fallback when model is not available)"""
        if not ecg_signal or len(ecg_signal) == 0:
            return {
                'arrhythmia_type': 'Normal Sinus Rhythm',
                'confidence': 50.0,
                'severity': 'low'
            }
        
        ecg_array = np.array(ecg_signal)
        features = self.extract_features(ecg_signal)
        
        # Rule-based classification
        std = features['std']
        mean = features['mean']
        range_val = features['range']
        
        # Detect irregular patterns (AFib)
        if std > 0.5 and range_val > 2.0:
            return {
                'arrhythmia_type': 'Atrial Fibrillation (AFib)',
                'confidence': 75.0,
                'severity': 'high'
            }
        
        # Detect high heart rate (Tachycardia)
        if heart_rate and heart_rate > 100:
            if heart_rate > 150:
                return {
                    'arrhythmia_type': 'Ventricular Tachycardia (VT)',
                    'confidence': 80.0,
                    'severity': 'critical'
                }
            else:
                return {
                    'arrhythmia_type': 'Tachycardia',
                    'confidence': 70.0,
                    'severity': 'medium'
                }
        
        # Detect low heart rate (Bradycardia)
        if heart_rate and heart_rate < 60:
            return {
                'arrhythmia_type': 'Bradycardia',
                'confidence': 75.0,
                'severity': 'medium'
            }
        
        # Detect premature beats (PVC)
        if std > 0.3 and range_val > 1.5:
            return {
                'arrhythmia_type': 'Premature Ventricular Contraction (PVC)',
                'confidence': 65.0,
                'severity': 'low'
            }
        
        # Normal rhythm
        return {
            'arrhythmia_type': 'Normal Sinus Rhythm',
            'confidence': 85.0,
            'severity': 'low'
        }
    
    def predict(self, ecg_signal, heart_rate=None):
        """
        Main prediction method
        Args:
            ecg_signal: List of ECG voltage values
            heart_rate: Optional heart rate value
        Returns:
            Dictionary with arrhythmia_type, confidence, and severity
        """
        # Try model prediction first
        model_prediction = self.predict_with_model(ecg_signal)
        
        if model_prediction:
            # Map model prediction to arrhythmia type
            pred_idx = int(model_prediction['prediction']) if isinstance(model_prediction['prediction'], (int, np.integer)) else 0
            if pred_idx < len(self.arrhythmia_types):
                arrhythmia_type = self.arrhythmia_types[pred_idx]
            else:
                arrhythmia_type = 'Normal Sinus Rhythm'
            
            # Get confidence from probabilities
            if model_prediction['probabilities']:
                confidence = max(model_prediction['probabilities']) * 100
            else:
                confidence = 80.0
            
            # Determine severity based on arrhythmia type
            severity = self._determine_severity(arrhythmia_type)
            
            return {
                'arrhythmia_type': arrhythmia_type,
                'confidence': float(confidence),
                'severity': severity
            }
        
        # Fallback to rule-based prediction
        return self.predict_with_rules(ecg_signal, heart_rate)
    
    def _determine_severity(self, arrhythmia_type):
        """Determine severity based on arrhythmia type"""
        critical_types = ['Ventricular Tachycardia (VT)', 'Atrial Fibrillation (AFib)']
        high_types = ['Atrial Flutter', 'Supraventricular Tachycardia (SVT)']
        medium_types = ['Tachycardia', 'Bradycardia']
        
        if arrhythmia_type in critical_types:
            return 'critical'
        elif arrhythmia_type in high_types:
            return 'high'
        elif arrhythmia_type in medium_types:
            return 'medium'
        else:
            return 'low'

# Create a global instance
predictor = ArrhythmiaPredictor()




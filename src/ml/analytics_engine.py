import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.linear_model import LogisticRegression, LinearRegression
from sklearn.cluster import KMeans, DBSCAN
from sklearn.preprocessing import StandardScaler, MinMaxScaler
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import mean_squared_error, accuracy_score, classification_report
from sklearn.decomposition import PCA
from sklearn.feature_extraction import FeatureHasher
import joblib
import pickle
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Any
import logging
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

logger = logging.getLogger(__name__)

class FootballAnalyticsEngine:
    """Advanced machine learning engine for football analytics"""
    
    def __init__(self):
        self.models = {}
        self.scalers = {}
        self.feature_importance = {}
        self.model_performance = {}
        self.load_or_initialize_models()
    
    def load_or_initialize_models(self):
        """Load existing models or initialize new ones"""
        models_dir = Path("models")
        models_dir.mkdir(exist_ok=True)
        
        # Define model types
        model_types = {
            'goal_prediction': RandomForestRegressor(n_estimators=100, random_state=42),
            'possession_analysis': RandomForestClassifier(n_estimators=100, random_state=42),
            'tactical_effectiveness': RandomForestRegressor(n_estimators=100, random_state=42),
            'player_performance': RandomForestRegressor(n_estimators=100, random_state=42),
            'injury_risk': RandomForestClassifier(n_estimators=100, random_state=42),
            'formation_effectiveness': RandomForestRegressor(n_estimators=100, random_state=42),
            'momentum_prediction': LinearRegression(),
            'style_classification': RandomForestClassifier(n_estimators=100, random_state=42)
        }
        
        for model_name, model in model_types.items():
            model_path = models_dir / f"{model_name}.pkl"
            scaler_path = models_dir / f"{model_name}_scaler.pkl"
            
            if model_path.exists():
                try:
                    self.models[model_name] = joblib.load(model_path)
                    if scaler_path.exists():
                        self.scalers[model_name] = joblib.load(scaler_path)
                    logger.info(f"Loaded model: {model_name}")
                except Exception as e:
                    logger.warning(f"Failed to load {model_name}: {e}")
                    self.models[model_name] = model
                    self.scalers[model_name] = StandardScaler()
            else:
                self.models[model_name] = model
                self.scalers[model_name] = StandardScaler()
                logger.info(f"Initialized new model: {model_name}")
    
    def extract_features(self, match_data: Dict) -> pd.DataFrame:
        """Extract features from match data"""
        features = []
        
        for result in match_data.get('results', []):
            feature_vector = self._extract_single_frame_features(result)
            features.append(feature_vector)
        
        if not features:
            return pd.DataFrame()
        
        df = pd.DataFrame(features)
        return df
    
    def _extract_single_frame_features(self, frame_data: Dict) -> Dict:
        """Extract features from a single frame"""
        features = {}
        
        # Basic metrics
        features['timestamp'] = frame_data.get('timestamp', 0)
        
        # Formation features
        formations = frame_data.get('formations', {})
        features['team1_formation'] = self._encode_formation(formations.get('team1', '4-4-2'))
        features['team2_formation'] = self._encode_formation(formations.get('team2', '4-4-2'))
        
        # Positioning features
        positioning = frame_data.get('positioning', {})
        features['compactness'] = positioning.get('compactness', 0.5)
        features['width'] = positioning.get('width', 0.5)
        features['depth'] = positioning.get('depth', 0.5)
        features['ball_attraction'] = positioning.get('ball_attraction', 0.5)
        
        # Event features
        events = frame_data.get('events', [])
        features['pressing_events'] = len([e for e in events if e.get('type') == 'pressing'])
        features['pass_events'] = len([e for e in events if e.get('type') == 'pass'])
        features['tackle_events'] = len([e for e in events if e.get('type') == 'tackle'])
        features['shot_events'] = len([e for e in events if e.get('type') == 'shot'])
        features['goal_events'] = len([e for e in events if e.get('type') == 'goal'])
        
        # Event intensity
        features['avg_event_intensity'] = np.mean([e.get('intensity', 0) for e in events]) if events else 0
        features['max_event_intensity'] = max([e.get('intensity', 0) for e in events]) if events else 0
        
        # Team-specific features
        for team in ['team1', 'team2']:
            team_events = [e for e in events if e.get('team') == team]
            features[f'{team}_pressing_intensity'] = np.mean([e.get('intensity', 0) for e in team_events if e.get('type') == 'pressing']) if team_events else 0
            features[f'{team}_attacking_actions'] = len([e for e in team_events if e.get('type') in ['shot', 'pass']])
            features[f'{team}_defensive_actions'] = len([e for e in team_events if e.get('type') in ['tackle', 'interception']])
        
        return features
    
    def _encode_formation(self, formation: str) -> int:
        """Encode formation as numerical value"""
        formation_encoding = {
            '4-4-2': 1, '4-3-3': 2, '3-5-2': 3, '4-2-3-1': 4,
            '3-4-3': 5, '4-1-4-1': 6, '5-3-2': 7, '4-5-1': 8
        }
        return formation_encoding.get(formation, 0)
    
    def predict_goals(self, match_data: Dict) -> Dict:
        """Predict goals for both teams"""
        features_df = self.extract_features(match_data)
        
        if features_df.empty:
            return {'team1_goals': 0, 'team2_goals': 0, 'confidence': 0}
        
        # Prepare features for goal prediction
        X = self._prepare_features_for_prediction(features_df, 'goal_prediction')
        
        if X is None or X.empty:
            return {'team1_goals': 0, 'team2_goals': 0, 'confidence': 0}
        
        # Make predictions
        model = self.models.get('goal_prediction')
        if model is None:
            return {'team1_goals': 0, 'team2_goals': 0, 'confidence': 0}
        
        try:
            predictions = model.predict(X)
            avg_prediction = np.mean(predictions)
            
            # Simple heuristic for team-specific predictions
            team1_goals = max(0, avg_prediction * 0.6)
            team2_goals = max(0, avg_prediction * 0.4)
            
            return {
                'team1_goals': round(team1_goals, 2),
                'team2_goals': round(team2_goals, 2),
                'confidence': min(0.8, len(features_df) / 100)  # Confidence based on data amount
            }
        except Exception as e:
            logger.error(f"Error in goal prediction: {e}")
            return {'team1_goals': 0, 'team2_goals': 0, 'confidence': 0}
    
    def analyze_possession_patterns(self, match_data: Dict) -> Dict:
        """Analyze possession patterns"""
        features_df = self.extract_features(match_data)
        
        if features_df.empty:
            return {'possession_style': 'unknown', 'confidence': 0}
        
        X = self._prepare_features_for_prediction(features_df, 'possession_analysis')
        
        if X is None or X.empty:
            return {'possession_style': 'unknown', 'confidence': 0}
        
        model = self.models.get('possession_analysis')
        if model is None:
            return {'possession_style': 'unknown', 'confidence': 0}
        
        try:
            # Use clustering to identify possession patterns
            kmeans = KMeans(n_clusters=3, random_state=42)
            cluster_labels = kmeans.fit_predict(X)
            
            # Analyze cluster characteristics
            possession_styles = ['possession_based', 'counter_attacking', 'mixed']
            dominant_style = possession_styles[np.argmax(np.bincount(cluster_labels))]
            
            return {
                'possession_style': dominant_style,
                'confidence': min(0.7, len(features_df) / 50),
                'cluster_distribution': np.bincount(cluster_labels).tolist()
            }
        except Exception as e:
            logger.error(f"Error in possession analysis: {e}")
            return {'possession_style': 'unknown', 'confidence': 0}
    
    def evaluate_tactical_effectiveness(self, match_data: Dict) -> Dict:
        """Evaluate tactical effectiveness"""
        features_df = self.extract_features(match_data)
        
        if features_df.empty:
            return {'team1_effectiveness': 0, 'team2_effectiveness': 0, 'confidence': 0}
        
        X = self._prepare_features_for_prediction(features_df, 'tactical_effectiveness')
        
        if X is None or X.empty:
            return {'team1_effectiveness': 0, 'team2_effectiveness': 0, 'confidence': 0}
        
        model = self.models.get('tactical_effectiveness')
        if model is None:
            return {'team1_effectiveness': 0, 'team2_effectiveness': 0, 'confidence': 0}
        
        try:
            predictions = model.predict(X)
            avg_effectiveness = np.mean(predictions)
            
            # Normalize to 0-100 scale
            effectiveness_score = min(100, max(0, avg_effectiveness * 100))
            
            # Split between teams (simplified)
            team1_score = effectiveness_score * 0.55
            team2_score = effectiveness_score * 0.45
            
            return {
                'team1_effectiveness': round(team1_score, 2),
                'team2_effectiveness': round(team2_score, 2),
                'confidence': min(0.8, len(features_df) / 100)
            }
        except Exception as e:
            logger.error(f"Error in tactical effectiveness evaluation: {e}")
            return {'team1_effectiveness': 0, 'team2_effectiveness': 0, 'confidence': 0}
    
    def predict_player_performance(self, player_data: Dict) -> Dict:
        """Predict individual player performance"""
        # Extract player-specific features
        player_features = self._extract_player_features(player_data)
        
        if not player_features:
            return {'performance_score': 0, 'confidence': 0}
        
        X = pd.DataFrame([player_features])
        X = self._prepare_features_for_prediction(X, 'player_performance')
        
        if X is None or X.empty:
            return {'performance_score': 0, 'confidence': 0}
        
        model = self.models.get('player_performance')
        if model is None:
            return {'performance_score': 0, 'confidence': 0}
        
        try:
            prediction = model.predict(X)[0]
            performance_score = min(100, max(0, prediction * 100))
            
            return {
                'performance_score': round(performance_score, 2),
                'confidence': 0.6  # Moderate confidence for player predictions
            }
        except Exception as e:
            logger.error(f"Error in player performance prediction: {e}")
            return {'performance_score': 0, 'confidence': 0}
    
    def assess_injury_risk(self, player_data: Dict) -> Dict:
        """Assess player injury risk"""
        player_features = self._extract_player_features(player_data)
        
        if not player_features:
            return {'injury_risk': 'low', 'risk_score': 0, 'confidence': 0}
        
        X = pd.DataFrame([player_features])
        X = self._prepare_features_for_prediction(X, 'injury_risk')
        
        if X is None or X.empty:
            return {'injury_risk': 'low', 'risk_score': 0, 'confidence': 0}
        
        model = self.models.get('injury_risk')
        if model is None:
            return {'injury_risk': 'low', 'risk_score': 0, 'confidence': 0}
        
        try:
            risk_probability = model.predict_proba(X)[0][1] if hasattr(model, 'predict_proba') else 0.1
            risk_score = risk_probability * 100
            
            # Classify risk level
            if risk_score < 20:
                risk_level = 'low'
            elif risk_score < 40:
                risk_level = 'moderate'
            elif risk_score < 60:
                risk_level = 'high'
            else:
                risk_level = 'very_high'
            
            return {
                'injury_risk': risk_level,
                'risk_score': round(risk_score, 2),
                'confidence': 0.5  # Lower confidence for injury predictions
            }
        except Exception as e:
            logger.error(f"Error in injury risk assessment: {e}")
            return {'injury_risk': 'low', 'risk_score': 0, 'confidence': 0}
    
    def classify_playing_style(self, match_data: Dict) -> Dict:
        """Classify team playing style"""
        features_df = self.extract_features(match_data)
        
        if features_df.empty:
            return {'team1_style': 'unknown', 'team2_style': 'unknown', 'confidence': 0}
        
        X = self._prepare_features_for_prediction(features_df, 'style_classification')
        
        if X is None or X.empty:
            return {'team1_style': 'unknown', 'team2_style': 'unknown', 'confidence': 0}
        
        model = self.models.get('style_classification')
        if model is None:
            return {'team1_style': 'unknown', 'team2_style': 'unknown', 'confidence': 0}
        
        try:
            # Use clustering for style classification
            kmeans = KMeans(n_clusters=5, random_state=42)
            cluster_labels = kmeans.fit_predict(X)
            
            # Map clusters to styles
            styles = ['possession_based', 'counter_attacking', 'pressing_game', 'direct_play', 'mixed']
            
            # Analyze cluster characteristics to determine styles
            team1_style = self._determine_style_from_clusters(cluster_labels[:len(cluster_labels)//2], styles)
            team2_style = self._determine_style_from_clusters(cluster_labels[len(cluster_labels)//2:], styles)
            
            return {
                'team1_style': team1_style,
                'team2_style': team2_style,
                'confidence': min(0.7, len(features_df) / 50)
            }
        except Exception as e:
            logger.error(f"Error in style classification: {e}")
            return {'team1_style': 'unknown', 'team2_style': 'unknown', 'confidence': 0}
    
    def _determine_style_from_clusters(self, cluster_labels: np.ndarray, styles: List[str]) -> str:
        """Determine playing style from cluster analysis"""
        if len(cluster_labels) == 0:
            return 'mixed'
        
        # Count cluster occurrences
        cluster_counts = np.bincount(cluster_labels)
        dominant_cluster = np.argmax(cluster_counts)
        
        # Map dominant cluster to style
        if dominant_cluster < len(styles):
            return styles[dominant_cluster]
        else:
            return 'mixed'
    
    def predict_momentum_shifts(self, match_data: Dict) -> Dict:
        """Predict momentum shifts"""
        features_df = self.extract_features(match_data)
        
        if features_df.empty:
            return {'momentum_prediction': 'stable', 'confidence': 0}
        
        X = self._prepare_features_for_prediction(features_df, 'momentum_prediction')
        
        if X is None or X.empty:
            return {'momentum_prediction': 'stable', 'confidence': 0}
        
        model = self.models.get('momentum_prediction')
        if model is None:
            return {'momentum_prediction': 'stable', 'confidence': 0}
        
        try:
            predictions = model.predict(X)
            
            # Analyze trend in predictions
            if len(predictions) < 3:
                momentum = 'stable'
            else:
                recent_trend = np.mean(predictions[-3:]) - np.mean(predictions[:-3])
                
                if recent_trend > 0.1:
                    momentum = 'increasing'
                elif recent_trend < -0.1:
                    momentum = 'decreasing'
                else:
                    momentum = 'stable'
            
            return {
                'momentum_prediction': momentum,
                'confidence': min(0.6, len(features_df) / 100),
                'trend_strength': abs(recent_trend) if len(predictions) >= 6 else 0
            }
        except Exception as e:
            logger.error(f"Error in momentum prediction: {e}")
            return {'momentum_prediction': 'stable', 'confidence': 0}
    
    def _extract_player_features(self, player_data: Dict) -> Dict:
        """Extract features for player analysis"""
        features = {}
        
        # Physical features
        features['distance_covered'] = player_data.get('distance_covered', 0)
        features['average_speed'] = player_data.get('average_speed', 0)
        features['sprint_count'] = player_data.get('sprint_count', 0)
        features['max_speed'] = player_data.get('max_speed', 0)
        
        # Technical features
        features['passes_completed'] = player_data.get('passes_completed', 0)
        features['passes_attempted'] = player_data.get('passes_attempted', 1)  # Avoid division by zero
        features['pass_accuracy'] = features['passes_completed'] / features['passes_attempted'] if features['passes_attempted'] > 0 else 0
        features['shots_on_target'] = player_data.get('shots_on_target', 0)
        features['tackles_won'] = player_data.get('tackles_won', 0)
        features['interceptions'] = player_data.get('interceptions', 0)
        
        # Tactical features
        features['influence_score'] = player_data.get('influence_score', 0)
        features['work_rate'] = player_data.get('work_rate', 0)
        features['positional_discipline'] = player_data.get('positional_discipline', 0)
        
        return features
    
    def _prepare_features_for_prediction(self, features_df: pd.DataFrame, model_name: str) -> Optional[pd.DataFrame]:
        """Prepare features for model prediction"""
        if features_df.empty:
            return None
        
        # Select relevant features based on model
        feature_columns = self._get_feature_columns(model_name)
        
        if not feature_columns:
            # Use all numeric columns if no specific features defined
            feature_columns = features_df.select_dtypes(include=[np.number]).columns.tolist()
        
        # Filter available columns
        available_columns = [col for col in feature_columns if col in features_df.columns]
        
        if not available_columns:
            return None
        
        X = features_df[available_columns].fillna(0)
        
        # Scale features if scaler exists
        scaler = self.scalers.get(model_name)
        if scaler is not None:
            try:
                X_scaled = scaler.transform(X)
                return pd.DataFrame(X_scaled, columns=available_columns)
            except Exception as e:
                logger.warning(f"Scaling failed for {model_name}: {e}")
                return X
        
        return X
    
    def _get_feature_columns(self, model_name: str) -> List[str]:
        """Get relevant feature columns for each model"""
        feature_mappings = {
            'goal_prediction': [
                'pressing_events', 'shot_events', 'goal_events', 'avg_event_intensity',
                'team1_attacking_actions', 'team2_attacking_actions'
            ],
            'possession_analysis': [
                'compactness', 'width', 'depth', 'pass_events', 'team1_formation', 'team2_formation'
            ],
            'tactical_effectiveness': [
                'compactness', 'width', 'depth', 'ball_attraction', 'avg_event_intensity',
                'team1_pressing_intensity', 'team2_pressing_intensity'
            ],
            'player_performance': [
                'distance_covered', 'average_speed', 'pass_accuracy', 'influence_score',
                'work_rate', 'positional_discipline'
            ],
            'injury_risk': [
                'distance_covered', 'sprint_count', 'max_speed', 'work_rate'
            ],
            'style_classification': [
                'compactness', 'width', 'depth', 'pressing_events', 'pass_events',
                'team1_formation', 'team2_formation'
            ],
            'momentum_prediction': [
                'avg_event_intensity', 'max_event_intensity', 'pressing_events',
                'team1_attacking_actions', 'team2_attacking_actions'
            ]
        }
        
        return feature_mappings.get(model_name, [])
    
    def train_models(self, training_data: List[Dict]):
        """Train models with historical data"""
        logger.info("Starting model training...")
        
        for model_name in self.models.keys():
            try:
                self._train_single_model(model_name, training_data)
                logger.info(f"Trained model: {model_name}")
            except Exception as e:
                logger.error(f"Failed to train {model_name}: {e}")
        
        # Save trained models
        self.save_models()
    
    def _train_single_model(self, model_name: str, training_data: List[Dict]):
        """Train a single model"""
        # Extract features and labels from training data
        features_list = []
        labels_list = []
        
        for match in training_data:
            features_df = self.extract_features(match)
            if not features_df.empty:
                features_list.append(features_df)
                
                # Extract labels based on model type
                label = self._extract_label(match, model_name)
                if label is not None:
                    labels_list.extend([label] * len(features_df))
        
        if not features_list or not labels_list:
            logger.warning(f"Insufficient data for training {model_name}")
            return
        
        # Combine features
        X = pd.concat(features_list, ignore_index=True)
        y = np.array(labels_list[:len(X)])  # Ensure same length
        
        if len(X) < 10:  # Minimum data requirement
            logger.warning(f"Insufficient data for training {model_name}")
            return
        
        # Prepare features
        X_processed = self._prepare_features_for_prediction(X, model_name)
        if X_processed is None:
            return
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X_processed, y, test_size=0.2, random_state=42
        )
        
        # Train model
        model = self.models[model_name]
        model.fit(X_train, y_train)
        
        # Evaluate model
        y_pred = model.predict(X_test)
        
        if hasattr(model, 'predict_proba'):
            # Classification model
            accuracy = accuracy_score(y_test, y_pred)
            self.model_performance[model_name] = {'accuracy': accuracy}
        else:
            # Regression model
            mse = mean_squared_error(y_test, y_pred)
            self.model_performance[model_name] = {'mse': mse}
        
        # Store feature importance if available
        if hasattr(model, 'feature_importances_'):
            self.feature_importance[model_name] = dict(zip(X_processed.columns, model.feature_importances_))
    
    def _extract_label(self, match_data: Dict, model_name: str) -> Optional[float]:
        """Extract label for model training"""
        if model_name == 'goal_prediction':
            # Total goals in match
            total_goals = sum(len([e for e in result.get('events', []) if e.get('type') == 'goal']) 
                            for result in match_data.get('results', []))
            return total_goals
        
        elif model_name == 'possession_analysis':
            # Possession style (simplified)
            pressing_events = sum(len([e for e in result.get('events', []) if e.get('type') == 'pressing']) 
                                for result in match_data.get('results', []))
            return 1 if pressing_events > 10 else 0
        
        elif model_name == 'tactical_effectiveness':
            # Overall effectiveness score
            effectiveness = 0
            for result in match_data.get('results', []):
                positioning = result.get('positioning', {})
                effectiveness += positioning.get('compactness', 0.5) + positioning.get('width', 0.5)
            return effectiveness / len(match_data.get('results', [1]))
        
        elif model_name == 'player_performance':
            # Player performance score (simplified)
            return 75.0  # Default score
        
        elif model_name == 'injury_risk':
            # Injury risk (simplified)
            return 0.1  # Low risk by default
        
        elif model_name == 'style_classification':
            # Playing style (simplified)
            return 0  # Default style
        
        elif model_name == 'momentum_prediction':
            # Momentum trend (simplified)
            return 0.0  # Stable momentum
        
        return None
    
    def save_models(self):
        """Save trained models"""
        models_dir = Path("models")
        models_dir.mkdir(exist_ok=True)
        
        for model_name, model in self.models.items():
            try:
                model_path = models_dir / f"{model_name}.pkl"
                joblib.dump(model, model_path)
                
                # Save scaler
                scaler = self.scalers.get(model_name)
                if scaler is not None:
                    scaler_path = models_dir / f"{model_name}_scaler.pkl"
                    joblib.dump(scaler, scaler_path)
                
                logger.info(f"Saved model: {model_name}")
            except Exception as e:
                logger.error(f"Failed to save {model_name}: {e}")
    
    def get_model_performance(self) -> Dict:
        """Get model performance metrics"""
        return self.model_performance
    
    def get_feature_importance(self) -> Dict:
        """Get feature importance for models"""
        return self.feature_importance
    
    def generate_insights(self, match_data: Dict) -> Dict:
        """Generate comprehensive insights using all models"""
        insights = {
            'goal_prediction': self.predict_goals(match_data),
            'possession_analysis': self.analyze_possession_patterns(match_data),
            'tactical_effectiveness': self.evaluate_tactical_effectiveness(match_data),
            'style_classification': self.classify_playing_style(match_data),
            'momentum_prediction': self.predict_momentum_shifts(match_data),
            'generated_at': datetime.now().isoformat()
        }
        
        return insights

# Global analytics engine instance
analytics_engine = FootballAnalyticsEngine()

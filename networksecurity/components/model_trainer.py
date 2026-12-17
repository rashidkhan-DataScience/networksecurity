import os,sys
from networksecurity.exception.exception import NetworkSecurityException
from networksecurity.logging.logger import logging
from networksecurity.utils.ml_utils.model.estimator import NetworkModel
from networksecurity.entity.artifact_entity import DataTransformationArtifact,ModelTrainerArtifact
from networksecurity.entity.config_entity import ModelTrainerConfig
from networksecurity.utils.ml_utils.metric.classification_metric import get_classification_score
from networksecurity.utils.main_utils.utils import (
    save_object,load_object,evaluate_models,
    save_numpy_array_data, load_numpy_array
    )
from sklearn.ensemble import RandomForestClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import GradientBoostingClassifier,AdaBoostClassifier
from sklearn.linear_model import LogisticRegression
from xgboost import XGBClassifier
import mlflow
import warnings
warnings.filterwarnings('ignore')

class ModelTrainer:
    def __init__(self,model_trainer_config:ModelTrainerConfig,data_transformation_artifact:DataTransformationArtifact):
        try:
            self.model_trainer_config = model_trainer_config
            self.data_transformation_artifact = data_transformation_artifact
        except Exception as e:
            raise NetworkSecurityException(e,sys)

    def track_mlflow(self,best_model, classification_metric):
        try:
            with mlflow.start_run():
                classification_metrics= {
                "f1_score":classification_metric.f1_score,
                "precision_score":classification_metric.precision_score,
                "recall_score":classification_metric.recall_score
                }
                mlflow.log_metrics(classification_metrics)
                mlflow.sklearn.log_model(name="model",sk_model=best_model,serialization_format="cloudpickle")
        except Exception as e:
            raise NetworkSecurityException(e,sys)

         
    def train_model(self,X_train,y_train,X_test,y_test):
        try:
            models = {
                'Logistic Regression': LogisticRegression(verbose=1),
                'Decision Tree' : DecisionTreeClassifier(),
                'Random Forest' : RandomForestClassifier(verbose=1),
                'Gradient Boosting':GradientBoostingClassifier(verbose=1),
                'Adaboost' : AdaBoostClassifier(),
                'XG Boost' : XGBClassifier(tree_method='hist',device='cpu',n_jobs=-1)
            }

            params = {
                'Logistic Regression' : {},
                'Decision Tree' : {'criterion':['gini', 'entropy', 'log_loss'],
                                   'splitter':['random','best'],
                                   'max_features':['sqrt', 'log2']},
                'Random Forest' : {'n_estimators':[8,16,24,32,64,128,256],
                                   'criterion':['gini', 'entropy', 'log_loss'],
                                   'max_features':['sqrt', 'log2']},
                'Gradient Boosting' : {'loss':['log_loss', 'exponential'],
                                       'n_estimators':[8,16,24,32,64,128,256],
                                       'criterion':['friedman_mse', 'squared_error'],
                                       'learning_rate':[0.1,0.01,0.05,0.001]},
                'Adaboost' : {'learning_rate':[0.1,0.01,0.05,0.001],
                               'n_estimators':[8,16,24,32,64,128,256],
                               },
                'XG Boost' : {'booster': ['gbtree','dart'],
                               'verbosity':[2],
                               }
            }
            model_report:dict=evaluate_models(X_train=X_train,y_train=y_train,X_test=X_test,y_test=y_test,models=models,params=params)

            best_model_score = max(model_report.values())

            best_model_name = max(model_report, key=model_report.get)

            best_model = models[best_model_name]
            print(best_model,' : ',best_model_score)
            
            y_train_pred = best_model.predict(X_train)
            classification_train_metric = get_classification_score(y_train,y_train_pred)

            y_test_pred = best_model.predict(X_test)
            classification_test_metric = get_classification_score(y_test,y_test_pred)
            self.track_mlflow(best_model,classification_test_metric)

            preprocessor = load_object(self.data_transformation_artifact.transformed_object_file_path)
            model_dir_path = os.path.dirname(self.model_trainer_config.trained_model_file_path)
            os.makedirs(model_dir_path,exist_ok=True)

            Network_Model = NetworkModel(preprocessor,best_model)
            save_object(self.model_trainer_config.trained_model_file_path,Network_Model)

            save_object('final_model/model.pkl',best_model)

            model_trainer_artifact = ModelTrainerArtifact(self.model_trainer_config.trained_model_file_path,
                                 classification_train_metric,
                                 classification_test_metric)

            logging.info(f"Model Trainer Artifact : {model_trainer_artifact}")

            return model_trainer_artifact
        
        except Exception as e:
            raise NetworkSecurityException(e,sys)


    def initiate_model_trainer(self)->ModelTrainerArtifact:
                try:
                    train_file_path:str = self.data_transformation_artifact.transformed_train_file_path
                    test_file_path:str=self.data_transformation_artifact.transformed_test_file_path
    
                    train_arr = load_numpy_array(train_file_path)
                    test_arr = load_numpy_array(test_file_path)
    
                    X_train,y_train,X_test,y_test = (
                        train_arr[:,:-1],
                        train_arr[:,-1],
                        test_arr[:,:-1],
                        test_arr[:,-1]
                    )
                    
                    model_trainer_artifact = self.train_model(X_train,y_train,X_test,y_test)
                    return model_trainer_artifact
                
                except Exception as e:
                    raise NetworkSecurityException(e,sys)
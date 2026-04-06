import os
import logging
from typing import Optional, List, Dict, Any
from dotenv import load_dotenv
from google.cloud import storage, bigquery
from google.api_core import exceptions as google_exceptions
import pandas as pd
from sqlalchemy import create_engine
import google.generativeai as genai

# Configuração de Logging para Produção
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("pipeline.log")
    ]
)
logger = logging.getLogger("DataPipelineRobot")

load_dotenv()

class DataPipelineRobot:
    """
    Robô de IA para gerenciamento de pipeline de dados.
    Conecta banco local ao GCS e BigQuery com monitoramento de IA.
    """
    def __init__(self):
        self._validate_env()
        self.project_id = os.getenv("GCP_PROJECT_ID")
        self.bucket_name = os.getenv("GCS_BUCKET_NAME")
        self.dataset_id = os.getenv("BQ_DATASET_ID")
        self.db_url = os.getenv("LOCAL_DB_URL")
        self.api_key = os.getenv("GOOGLE_API_KEY")
        
        # Inicializa Clientes GCP
        self.storage_client = storage.Client()
        self.bq_client = bigquery.Client()
        
        # Configuração IA Gemini
        self.model = self._setup_ai()

    def _validate_env(self):
        """Valida se todas as variáveis de ambiente necessárias estão presentes."""
        required_vars = ["GCP_PROJECT_ID", "GCS_BUCKET_NAME", "BQ_DATASET_ID", "LOCAL_DB_URL"]
        missing = [var for var in required_vars if not os.getenv(var)]
        if missing:
            raise EnvironmentError(f"Variáveis de ambiente ausentes: {', '.join(missing)}")

    def _setup_ai(self) -> Optional[genai.GenerativeModel]:
        """Configura o modelo de IA se a API Key estiver presente."""
        if self.api_key:
            try:
                genai.configure(api_key=self.api_key)
                return genai.GenerativeModel("gemini-pro")
            except Exception as e:
                logger.warning(f"Falha ao configurar IA: {e}")
        return None

    def extract_from_db(self, query: str) -> pd.DataFrame:
        """Extrai dados do banco local com tratamento de erro e logging."""
        try:
            logger.info(f"Iniciando extração do banco local...")
            engine = create_engine(self.db_url)
            with engine.connect() as connection:
                df = pd.read_sql(query, connection)
            logger.info(f"Extração concluída: {len(df)} registros obtidos.")
            return df
        except Exception as e:
            logger.error(f"Erro na extração SQL: {e}")
            raise

    def upload_to_gcs(self, df: pd.DataFrame, destination_blob_name: str) -> str:
        """Upload eficiente para o GCS com verificação."""
        try:
            logger.info(f"Fazendo upload para gs://{self.bucket_name}/{destination_blob_name}")
            bucket = self.storage_client.bucket(self.bucket_name)
            blob = bucket.blob(destination_blob_name)
            
            # Converte e sobe via stream/string (pode ser otimizado para arquivos gigantes)
            blob.upload_from_string(
                df.to_csv(index=False),
                content_type='text/csv'
            )
            
            gcs_path = f"gs://{self.bucket_name}/{destination_blob_name}"
            logger.info(f"Upload concluído com sucesso.")
            return gcs_path
        except google_exceptions.GoogleCloudError as e:
            logger.error(f"Erro no GCS: {e}")
            raise

    def load_to_bigquery(self, 
                          gcs_uri: str, 
                          table_id: str, 
                          write_disposition: str = "WRITE_TRUNCATE",
                          schema: Optional[List[bigquery.SchemaField]] = None) -> bigquery.LoadJob:
        """Carrega dados no BigQuery com suporte a schema e controle de escrita."""
        try:
            logger.info(f"Iniciando carga no BigQuery: {self.dataset_id}.{table_id}")
            table_ref = f"{self.project_id}.{self.dataset_id}.{table_id}"
            
            job_config = bigquery.LoadJobConfig(
                source_format=bigquery.SourceFormat.CSV,
                skip_leading_rows=1,
                autodetect=True if schema is None else False,
                schema=schema,
                write_disposition=write_disposition
            )
            
            load_job = self.bq_client.load_table_from_uri(
                gcs_uri,
                table_ref,
                job_config=job_config
            )
            
            result = load_job.result()  # Aguarda a conclusão
            logger.info(f"Carga no BigQuery finalizada. Status: {result.state}")
            return result
        except Exception as e:
            logger.error(f"Erro no BigQuery: {e}")
            raise

    def ask_ai_status(self, context_message: str) -> str:
        """Solicita diagnóstico da IA sobre o estado da pipeline."""
        if not self.model:
            return "Diagnóstico indisponível: IA não configurada."
        
        try:
            prompt = (
                f"Você é um Engenheiro de Dados Sênior. Analise o seguinte status/erro "
                f"da pipeline de produção e forneça um resumo executivo e sugestão técnica: {context_message}"
            )
            response = self.model.generate_content(prompt)
            return response.text
        except Exception as e:
            return f"Erro ao consultar IA: {str(e)}"

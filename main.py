import os
import logging
from typing import Dict, List
from pipeline_robot import DataPipelineRobot, logger as robot_logger

# Configurações de Tabelas para a Pipeline
# Em produção, isso poderia vir de um JSON ou banco de metadados
PIPELINE_CONFIG: List[Dict[str, str]] = [
    {
        "query": "SELECT * FROM orders",
        "gcs_filename": "extracts/orders_prod.csv",
        "bq_table": "orders_table"
    }
    # Adicione mais tabelas aqui
]

def run_production_pipeline():
    """
    Executa a pipeline de produção com tratamento de erros centralizado
    e monitoramento por IA.
    """
    robot_logger.info("--- Iniciando Ciclo de Pipeline de Produção ---")
    
    try:
        robot = DataPipelineRobot()
    except EnvironmentError as env_err:
        robot_logger.critical(f"Falha na inicialização: {env_err}")
        return

    for config in PIPELINE_CONFIG:
        table_name = config["bq_table"]
        robot_logger.info(f"Processando tabela: {table_name}")
        
        try:
            # 1. Extração
            df = robot.extract_from_db(config["query"])
            
            if df.empty:
                robot_logger.warning(f"Nenhum dado encontrado para {table_name}. Pulando...")
                continue

            # 2. Upload GCS
            gcs_uri = robot.upload_to_gcs(df, config["gcs_filename"])

            # 3. Carga BigQuery
            robot.load_to_bigquery(gcs_uri, table_name)
            
            success_msg = f"Tabela {table_name} processada com sucesso."
            robot_logger.info(success_msg)
            
            # Opcional: Relatório de IA para sucesso
            # print(f"IA Admin: {robot.ask_ai_status(success_msg)}")

        except Exception as e:
            error_context = f"Erro crítico processando {table_name}: {str(e)}"
            robot_logger.error(error_context)
            
            # IA Admin entra em ação no erro
            ai_diagnosis = robot.ask_ai_status(error_context)
            robot_logger.info(f"Diagnóstico da IA Admin:\n{ai_diagnosis}")
            
            # Em produção, aqui você enviaria um alerta (Slack, Email, PagerDuty)

    robot_logger.info("--- Ciclo de Pipeline Finalizado ---")

if __name__ == "__main__":
    run_production_pipeline()

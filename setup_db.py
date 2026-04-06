import sqlite3
import pandas as pd
import os

def init_db():
    db_name = "local_database.db"
    conn = sqlite3.connect(db_name)
    
    # Create a dummy table
    data = {
        'id': [1, 2, 3, 4, 5],
        'name': ['Item 1', 'Item 2', 'Item 3', 'Item 4', 'Item 5'],
        'value': [10.5, 20.0, 15.75, 5.0, 30.1],
        'created_at': pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')
    }
    df = pd.DataFrame(data)
    df.to_sql('orders', conn, if_exists='replace', index=False)
    
    print(f"Banco de dados local '{db_name}' criado com sucesso com a tabela 'orders'.")
    conn.close()

if __name__ == "__main__":
    init_db()

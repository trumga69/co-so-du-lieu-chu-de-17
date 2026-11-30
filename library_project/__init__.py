import os
from dotenv import load_dotenv

load_dotenv()

if os.getenv("DB_ENGINE", "sqlite").lower() == "mysql":
    import pymysql

    pymysql.version_info = (2, 2, 7, "final", 0)
    pymysql.install_as_MySQLdb()

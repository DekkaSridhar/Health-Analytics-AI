import pandas as pd
import sqlite3
from sqlite3 import Error
import warnings
import sys
import os
warnings.filterwarnings('ignore')

class DatabaseSetup:
    """Handle SQLite database creation and data loading from Excel files"""
    
    def __init__(self, db_path='health_analytics.db'):
        """
        Initialize database connection parameters
        
        Args:
            db_path: Path to SQLite database file (will be created if doesn't exist)
        """
        self.db_path = db_path
        self.connection = None
        
    def connect(self):
        """Establish connection to the SQLite database"""
        try:
            # Create database file if it doesn't exist
            self.connection = sqlite3.connect(self.db_path)
            # Enable foreign key constraints
            self.connection.execute("PRAGMA foreign_keys = ON")
            print(f"[SUCCESS] Connected to SQLite database: {self.db_path}")
            return self.connection
            
        except Error as e:
            print(f"[ERROR] Failed to connect to database: {e}")
            sys.exit(1)
    
    def create_tables(self):
        """Create tables for both datasets with proper schema"""
        try:
            cursor = self.connection.cursor()
            
            # Drop existing tables if they exist
            cursor.execute("DROP TABLE IF EXISTS physical_activity")
            cursor.execute("DROP TABLE IF EXISTS patient_health")
            
            # Create patient_health table
            create_patient_health_query = """
            CREATE TABLE patient_health (
                Patient_Number INTEGER PRIMARY KEY,
                Blood_Pressure_Abnormality INTEGER,
                Level_of_Hemoglobin REAL,
                Genetic_Pedigree_Coefficient REAL,
                Age INTEGER,
                BMI REAL,
                Sex INTEGER,
                Pregnancy INTEGER,
                Smoking INTEGER,
                salt_content_in_the_diet INTEGER,
                alcohol_consumption_per_day REAL,
                Level_of_Stress INTEGER,
                Chronic_kidney_disease INTEGER,
                Adrenal_and_thyroid_disorders INTEGER
            )
            """
            cursor.execute(create_patient_health_query)
            print("[SUCCESS] Table 'patient_health' created successfully")
            
            # Create indexes for patient_health
            cursor.execute("CREATE INDEX idx_age ON patient_health(Age)")
            cursor.execute("CREATE INDEX idx_bmi ON patient_health(BMI)")
            cursor.execute("CREATE INDEX idx_sex ON patient_health(Sex)")
            cursor.execute("CREATE INDEX idx_stress ON patient_health(Level_of_Stress)")
            cursor.execute("CREATE INDEX idx_blood_pressure ON patient_health(Blood_Pressure_Abnormality)")
            print("[SUCCESS] Indexes created for 'patient_health'")
            
            # Create physical_activity table
            create_physical_activity_query = """
            CREATE TABLE physical_activity (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                Patient_Number INTEGER NOT NULL,
                Day_Number INTEGER NOT NULL,
                Physical_activity INTEGER,
                FOREIGN KEY (Patient_Number) REFERENCES patient_health(Patient_Number),
                UNIQUE(Patient_Number, Day_Number)
            )
            """
            cursor.execute(create_physical_activity_query)
            print("[SUCCESS] Table 'physical_activity' created successfully")
            
            # Create indexes for physical_activity
            cursor.execute("CREATE INDEX idx_patient ON physical_activity(Patient_Number)")
            cursor.execute("CREATE INDEX idx_day ON physical_activity(Day_Number)")
            cursor.execute("CREATE INDEX idx_activity ON physical_activity(Physical_activity)")
            print("[SUCCESS] Indexes created for 'physical_activity'")
            
            self.connection.commit()
            cursor.close()
            
        except Error as e:
            print(f"[ERROR] Failed to create tables: {e}")
            self.connection.rollback()
            sys.exit(1)
    
    def load_data_from_excel(self, dataset1_path, dataset2_path):
        """
        Load data from Excel files into database tables
        
        Args:
            dataset1_path: Path to Dataset1.xlsm
            dataset2_path: Path to Dataset2.xlsm
        """
        try:
            cursor = self.connection.cursor()
            
            # Load Dataset 1
            print(f"\n[INFO] Loading Dataset 1 from: {dataset1_path}")
            try:
                df1 = pd.read_excel(dataset1_path, engine='openpyxl')
            except Exception as e:
                print(f"[ERROR] Failed to read Dataset 1: {e}")
                sys.exit(1)
            
            # Clean column names
            df1.columns = df1.columns.str.strip()
            
            # Replace NaN with None for proper NULL handling
            df1 = df1.where(pd.notnull(df1), None)
            
            # Insert data into patient_health
            insert_query1 = """
            INSERT INTO patient_health (
                Patient_Number, Blood_Pressure_Abnormality, Level_of_Hemoglobin,
                Genetic_Pedigree_Coefficient, Age, BMI, Sex, Pregnancy, Smoking,
                salt_content_in_the_diet, alcohol_consumption_per_day,
                Level_of_Stress, Chronic_kidney_disease, Adrenal_and_thyroid_disorders
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            
            data1 = df1.values.tolist()
            cursor.executemany(insert_query1, data1)
            print(f"[SUCCESS] Inserted {len(df1)} records into 'patient_health'")
            
            # Load Dataset 2
            print(f"\n[INFO] Loading Dataset 2 from: {dataset2_path}")
            try:
                df2 = pd.read_excel(dataset2_path, engine='openpyxl')
            except Exception as e:
                print(f"[ERROR] Failed to read Dataset 2: {e}")
                sys.exit(1)
            
            # Clean column names
            df2.columns = df2.columns.str.strip()
            
            # Replace NaN with None
            df2 = df2.where(pd.notnull(df2), None)
            
            # Insert data into physical_activity
            insert_query2 = """
            INSERT INTO physical_activity (
                Patient_Number, Day_Number, Physical_activity
            ) VALUES (?, ?, ?)
            """
            
            data2 = df2.values.tolist()
            cursor.executemany(insert_query2, data2)
            print(f"[SUCCESS] Inserted {len(df2)} records into 'physical_activity'")
            
            self.connection.commit()
            cursor.close()
            
            print("\n" + "="*70)
            print("[SUCCESS] All data loaded successfully!")
            print("="*70)
            
        except Error as e:
            print(f"[ERROR] Database error during data loading: {e}")
            self.connection.rollback()
            sys.exit(1)
        except Exception as e:
            print(f"[ERROR] Unexpected error during data loading: {e}")
            self.connection.rollback()
            sys.exit(1)
    
    def verify_data(self):
        """Verify data was loaded correctly"""
        try:
            cursor = self.connection.cursor()
            
            # Check patient_health count
            cursor.execute("SELECT COUNT(*) FROM patient_health")
            count1 = cursor.fetchone()[0]
            print(f"\n[INFO] patient_health total records: {count1}")
            
            # Check physical_activity count
            cursor.execute("SELECT COUNT(*) FROM physical_activity")
            count2 = cursor.fetchone()[0]
            print(f"[INFO] physical_activity total records: {count2}")
            
            # Check data integrity - patients with activity data
            cursor.execute("""
                SELECT COUNT(DISTINCT p.Patient_Number) 
                FROM patient_health p
                INNER JOIN physical_activity a ON p.Patient_Number = a.Patient_Number
            """)
            linked_patients = cursor.fetchone()[0]
            print(f"[INFO] Patients with activity data: {linked_patients}")
            
            # Sample query to verify join works
            cursor.execute("""
                SELECT 
                    p.Patient_Number, 
                    p.Age, 
                    p.BMI, 
                    ROUND(AVG(a.Physical_activity), 2) as avg_steps,
                    COUNT(a.Day_Number) as days_recorded
                FROM patient_health p
                LEFT JOIN physical_activity a ON p.Patient_Number = a.Patient_Number
                GROUP BY p.Patient_Number, p.Age, p.BMI
                LIMIT 5
            """)
            
            print("\n[INFO] Sample joined data:")
            print("-" * 70)
            print("Patient_Number | Age | BMI  | Avg_Steps | Days_Recorded")
            print("-" * 70)
            for row in cursor.fetchall():
                print(f"{row[0]:14d} | {row[1]:3d} | {row[2]:4.1f} | {row[3]:9.2f} | {row[4]:13d}")
            print("-" * 70)
            
            cursor.close()
            
        except Error as e:
            print(f"[ERROR] Data verification failed: {e}")
    
    def close(self):
        """Close database connection"""
        if self.connection:
            self.connection.close()
            print("\n[SUCCESS] Database connection closed")


if __name__ == "__main__":
    # Configuration
    DB_PATH = r"C:\Users\15011\Documents\Python\Casestudy\health_analytics.db"
    
    DATASET1_PATH = r"C:\Users\15011\Documents\Python\Casestudy\Data\Dataset1.xlsm"
    DATASET2_PATH = r"C:\Users\15011\Documents\Python\Casestudy\Data\Dataset2.xlsm"
    
    print("="*70)
    print("Health Analytics Database Setup (SQLite)")
    print("="*70)
    
    # Initialize and setup database
    db_setup = DatabaseSetup(DB_PATH)
    
    try:
        # Step 1: Connect to database (creates file if doesn't exist)
        print("\n[STEP 1] Connecting to SQLite database...")
        db_setup.connect()
        
        # Step 2: Create tables
        print("\n[STEP 2] Creating tables...")
        db_setup.create_tables()
        
        # Step 3: Load data from Excel files
        print("\n[STEP 3] Loading data from Excel files...")
        db_setup.load_data_from_excel(DATASET1_PATH, DATASET2_PATH)
        
        # Step 4: Verify data
        print("\n[STEP 4] Verifying data integrity...")
        db_setup.verify_data()
        
        print("\n" + "="*70)
        print("[COMPLETE] Database setup completed successfully!")
        print(f"[INFO] Database file location: {DB_PATH}")
        print("="*70)
        
    except Exception as e:
        print(f"\n[FATAL] Setup failed: {e}")
        sys.exit(1)
    
    finally:
        db_setup.close()

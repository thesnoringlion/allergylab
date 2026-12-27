import os
from dbconnect import connection
import csv
import glob
import time
from decimal import Decimal, InvalidOperation

folder_path = os.environ['FOLDER_PATH']

for attempt in range(5, 0, -1):
    try:
        c, conn = connection()
        print("connected")
        break
    except Exception as e:
        print(f"failed to connect due to {type(e)}, {attempt - 1} retries left")
        time.sleep(5)
else:
    raise RuntimeError("Could not connect to the database after 5 attempts")

while True:
    try:
        # Find all the CSV files in a directory and loop through them
        csv_files = glob.glob(os.path.join(folder_path, '*.csv'))
        for filename in csv_files:
            print("Found File: ", filename)
            import_failed = False
            # Open the CSV file and read the data
            with open(filename, mode='r', newline='', encoding='utf-8-sig') as file:
                csv_data = csv.reader(file, skipinitialspace=True)
                # For each row of CSV data, prepare a SQL INSERT statement
                for row in csv_data:
                    if len(row) != 11:
                        raise ValueError(
                            f"{filename}: expected 11 columns, found {len(row)}"
                        )

                    values = [value.strip().strip("'").strip('"') for value in row]
                    values[0] = int(values[0])
                    values[2] = values[2].upper() in ('TRUE', '1')
                    for index in range(3, 11):
                        try:
                            values[index] = Decimal(values[index])
                        except InvalidOperation as e:
                            raise ValueError(
                                f"{filename}: invalid numeric value in column "
                                f"{index + 1}: {row[index]!r}"
                            ) from e

                    query = (
                        "INSERT INTO `foods` "
                        "(`id`,`name`,`lab_product`,`serving_size_g`,`gluten_g`,"
                        "`lactose_g`,`egg_g`,`alpha_gal_g`,`ara_h_1_g`,`ara_h_3_g`,"
                        "`fructose_g`) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)"
                    )
                    print("Importing:", values)
                    # Insert the data into the database
                    try:
                        print("Updating Database")
                        c.execute(query, values)
                        conn.commit()
                    # 'Catch' any exceptions
                    except Exception as e:
                        print("Database Update Error: ", e)
                        conn.rollback()
                        import_failed = True
            # Remove the file only after every row is loaded successfully
            if not import_failed:
                print("Complete - Removing File: ", filename)
                os.remove(filename)
    except Exception as e:
        print(f"ERROR: {e}")
    # Sleep for 5 seconds
    time.sleep(5)

conn.close()
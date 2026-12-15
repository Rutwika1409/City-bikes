
from etl.extract import extract_data
from etl.spark_session import create_spark_session
from etl.transform import transform_data
from etl.load import load_data


def main():
    extract_data()
    spark = create_spark_session()
    try:
        status, info, combined, analytics = transform_data(spark)
        load_data(status, info, combined, analytics)
    finally:
        spark.stop()


if __name__ == "__main__":
    main()

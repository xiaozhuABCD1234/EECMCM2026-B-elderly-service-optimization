from code.data_preprocessing.clean_data import clean_and_save
from code.models.model_1_prediction import solve_problem1


def main():
    print("=" * 60)
    print("步骤1：数据清洗")
    print("=" * 60)
    clean_and_save()

    print("\n" + "=" * 60)
    print("步骤2：问题1 — 老人数量预测与服务需求")
    print("=" * 60)
    solve_problem1()


if __name__ == "__main__":
    main()

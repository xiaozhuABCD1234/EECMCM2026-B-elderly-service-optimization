from code.data_preprocessing.clean_data import clean_and_save
from code.models.model_1_prediction import solve_problem1
from code.models.model_2_optimization import solve_problem2
from code.models.model_3_pricing import solve_problem3
from code.models.model_4_sensitivity import solve_problem4


def main():
    print("=" * 60)
    print("步骤1：数据清洗")
    print("=" * 60)
    clean_and_save()

    print("\n" + "=" * 60)
    print("步骤2：问题1 — 老人数量预测与服务需求")
    print("=" * 60)
    solve_problem1()

    print("\n" + "=" * 60)
    print("步骤3：问题2 — 服务站选址与规模优化")
    print("=" * 60)
    solve_problem2()

    print("\n" + "=" * 60)
    print("步骤4：问题3 — 服务定价与政府补贴优化")
    print("=" * 60)
    solve_problem3()

    print("\n" + "=" * 60)
    print("步骤5：问题4 — 灵敏度分析与方案比较")
    print("=" * 60)
    solve_problem4()

    print("\n" + "=" * 60)
    print("全部问题求解完成！")
    print("=" * 60)


if __name__ == "__main__":
    main()

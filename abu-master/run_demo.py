# -*- encoding:utf-8 -*-
"""阿布量化快速验证脚本：使用内置沙盒数据跑一遍回测"""
from __future__ import print_function

import os
import sys

# 确保能 import 本仓库的 abupy
ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)


def main():
    import matplotlib
    matplotlib.use('Agg')  # 无 GUI 环境下也能出图

    import abupy
    from abupy import abu, env
    from abupy import AbuFactorBuyBreak, AbuFactorAtrNStop, AbuFactorPreAtrNStop
    from abupy import AbuMetricsBase

    print('=' * 50)
    print('阿布量化 demo 启动')
    print('abupy 版本:', abupy.__version__)
    print('=' * 50)

    # 使用内置沙盒数据，无需联网
    env.enable_example_env_ipython()

    buy_factors = [
        {'xd': 60, 'class': AbuFactorBuyBreak},
        {'xd': 42, 'class': AbuFactorBuyBreak},
    ]
    sell_factors = [
        {'stop_loss_n': 0.5, 'stop_win_n': 3.0, 'class': AbuFactorAtrNStop},
        {'pre_atr_n': 1.0, 'class': AbuFactorPreAtrNStop},
    ]
    choice_symbols = ['usTSLA', 'usAAPL', 'usBIDU']

    print('开始回测，股票池:', choice_symbols)
    abu_result, kl_pd_manager = abu.run_loop_back(
        read_cash=1000000,
        buy_factors=buy_factors,
        sell_factors=sell_factors,
        choice_symbols=choice_symbols,
        n_folds=2,
        n_process_kl=1,      # Windows 下单进程更稳定
        n_process_pick=1,
    )

    if abu_result is None:
        print('回测失败，请检查环境或数据')
        sys.exit(1)

    print('\n--- 回测概览 ---')
    AbuMetricsBase.show_general(*abu_result, only_show_returns=True, only_info=True)
    print('\ndemo 运行成功！')
    print('下一步：jupyter notebook 打开 abupy_lecture/ 或 ipython/ 目录学习')


if __name__ == '__main__':
    main()

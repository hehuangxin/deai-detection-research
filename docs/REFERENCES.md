# 参考文献

> 格式参照 GB/T 7714—2015 著录规则，并附 arXiv / DOI / 仓库地址便于核查。
> 检索日期：2026-12-26。

## 一、检测器原理与开源实现

[1] GEHRMANN S, STROBELT H, RUSH A M. GLTR: Statistical Detection and Visualization of Generated Text[C]//Proceedings of ACL 2019: System Demonstrations. Florence: ACL, 2019: 111-116. DOI:10.18653/v1/P19-3019. arXiv:1906.04043. https://github.com/HendrikStrobelt/detecting-fake-text

[2] ZELLERS R, HOLTZMAN A, ZHANG Y, et al. Defending Against Neural Fake News[C]//Advances in Neural Information Processing Systems 32 (NeurIPS 2019). 2019. arXiv:1905.12616.

[3] SOLAIMAN I, BRUNDAGE M, CLARK J, et al. Release Strategies and the Social Impacts of Language Models[R/OL]. arXiv:1908.09203, 2019. https://github.com/openai/gpt-2-output-dataset

[4] MITCHELL E, LEE Y, KHAZATSKY A, et al. DetectGPT: Zero-Shot Machine-Generated Text Detection Using Probability Curvature[C]//Proceedings of ICML 2023. PMLR, 2023. arXiv:2301.11305. https://github.com/eric-mitchell/detect-gpt

[5] BAO G, ZHAO Y, TENG Z, et al. Fast-DetectGPT: Efficient Zero-Shot Detection of Machine-Generated Text via Conditional Probability Curvature[C]//ICLR 2024. arXiv:2310.05130. https://github.com/baoguangsheng/fast-detect-gpt

[6] HANS A, SCHWARZSCHILD A, CHEREPANOVA V, et al. Spotting LLMs With Binoculars: Zero-Shot Detection of Machine-Generated Text[C]//Proceedings of ICML 2024. PMLR, 2024. arXiv:2401.12070. https://github.com/ahans30/Binoculars

[7] TIAN E, CUI A. GPTZero: Towards Detection of AI-Generated Text Using Perplexity and Burstiness[EB/OL]. 2023. https://gptzero.me

[8] WU J, YANG S, ZHAN R, et al. A Survey on LLM-Generated Text Detection: Necessity, Methods, and Future Directions[J/OL]. arXiv:2310.14724, 2023.

[9] LIU Y, et al. DetectRL: Benchmarking LLM-Generated Text Detection in Real-World Scenarios[C]//NeurIPS 2024 Datasets and Benchmarks. https://github.com/NLP2CT/DetectRL

## 二、水印与溯源

[10] KIRCHENBAUER J, GEIPING J, WEN Y, et al. A Watermark for Large Language Models[C]//Proceedings of ICML 2023. PMLR, 2023. arXiv:2301.10226. https://github.com/jwkirchenbauer/lm-watermarking

[11] KIRCHENBAUER J, GEIPING J, WEN Y, et al. On the Reliability of Watermarks for Large Language Models[C]//ICLR 2024. arXiv:2306.04634.

[12] DATHATHRI S, SEE A, GHAISAS S, et al. Scalable Watermarking for Identifying Large Language Model Outputs[J]. Nature, 2024, 634: 818-823. https://github.com/google-deepmind/synthid-text

[13] LI Y, et al. Text Watermarking Benchmark (WABA)[EB/OL]. https://github.com/THUYimingLi/Text-Watermarking-Benchmark

## 三、鲁棒性、攻防与评测基准

[14] DUGAN L, HWANG A, TRHLIK F, et al. RAID: A Shared Benchmark for Robust Evaluation of Machine-Generated Text Detectors[C]//Proceedings of ACL 2024. 2024: 12463-12492. arXiv:2405.07940. https://github.com/liamdugan/raid

[15] KRISHNA K, SONG Y, KARPINSKA M, et al. Paraphrasing Evades Detectors of AI-Generated Text, but Retrieval Is an Effective Defense[C]//NeurIPS 2023. arXiv:2303.13408.

[16] SADASIVAN V S, KUMAR A, BALASUBRAMANIAN S, et al. Can AI-Generated Text Be Reliably Detected?[J/OL]. arXiv:2303.11156, 2023.

[17] LU N, LIU S, HE R, et al. Large Language Models Can Be Guided to Evade AI-Generated Text Detection[J/OL]. arXiv:2305.10847, 2023.

## 四、公平性、教育伦理与检测工具实证评估

[18] LIANG W, YUKSEKGONUL M, MAO Y, et al. GPT Detectors Are Biased Against Non-Native English Writers[J]. Patterns, 2023, 4(7): 100779. https://github.com/Weixin-Liang/ChatGPT-Detector-Bias

[19] WEBER-WULFF D, MOLLERI J S, ZEIHE A, et al. Testing of Detection Tools for AI-Generated Text[J]. International Journal for Educational Integrity, 2023, 19: 26.

[20] PERKINS M, ROE J, POST U, et al. Academic Integrity Considerations of AI Large Language Models in the Post-COVID Era: Are Tools Really Mitigating the Problem?[J]. Journal of University Teaching and Learning Practice, 2024, 21(6).

## 五、法规与规范性文件

[21] 全国人民代表大会常务委员会. 中华人民共和国个人信息保护法[Z]. 2021-08-20.

[22] 国家互联网信息办公室, 国家发展和改革委员会, 教育部, 等. 生成式人工智能服务管理暂行办法[Z]. 2023-07-10.

[23] 中华人民共和国教育部. 高等学校预防与处理学术不端行为办法（教育部令第 40 号）[Z]. 2016-06-16.

## 六、可复用性说明

本项目的实验脚本、语料、对照数据、图表与报告均随仓库开源：
- 原理性复现实现：`deai/`
- 实验脚本：`scripts/`
- 对照数据：`data/`、`results/`
- 图表：`charts/`
- 报告：`docs/`、`README.md`

外部来源中特别值得引用的两段社区自述：
> RAID (ACL 2024) 伦理声明：「Detecting generated text is often accusatory in nature and can frequently result in disciplinary or punitive action taken against the accused party. This can cause significant harm even when detectors are correct, but especially when they are incorrect... the problem of false positives remains unsolved.」

> Binoculars 仓库 README：「This implementation is for academic purposes only and should not be considered as a consumer product. We also strongly caution against using Binoculars (or any detector) without human supervision.」

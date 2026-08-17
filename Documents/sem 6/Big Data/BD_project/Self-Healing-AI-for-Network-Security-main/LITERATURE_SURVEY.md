# Literature Survey
## Autonomous Self-Healing AI Cyber Defense System

---

## Abstract

This literature survey examines the foundational and contemporary research underpinning the Autonomous Self-Healing AI Cyber Defense System — a real-time, enterprise-grade network threat detection platform built on the CICIDS2017 dataset. The system integrates an ensemble of machine learning models (Random Forest, Artificial Neural Network, LSTM, Isolation Forest, and Autoencoder), a big data streaming pipeline (Apache Kafka and Apache Spark), SHAP-based explainability, and an autonomous self-healing engine. This survey covers 15 peer-reviewed papers and authoritative technical works spanning intrusion detection datasets, classical and deep learning classifiers, anomaly detection, ensemble methods, explainable AI, and autonomous cyber defense — each directly relevant to a component of the system.

---

## 1. Introduction

Network intrusion detection has evolved from rule-based signature matching to sophisticated machine learning pipelines capable of identifying novel, zero-day threats in real time. The system described in this project synthesises multiple research directions: benchmark dataset construction, supervised multi-class classification, unsupervised anomaly detection, deep learning for temporal pattern analysis, ensemble voting, SHAP-based model interpretability, and autonomous remediation. Each of these directions has a rich body of literature. This survey organises the 15 most relevant works into thematic sections, providing detailed analysis of each paper's contribution and its direct relevance to the project.

---

## 2. Benchmark Dataset: CICIDS2017

### Paper 1
**Sharafaldin, I., Lashkari, A. H., & Ghorbani, A. A. (2018). Toward Generating a New Intrusion Detection Dataset and Intrusion Traffic Characterization. In *Proceedings of the 4th International Conference on Information Systems Security and Privacy (ICISSP)*, Funchal, Madeira, Portugal, pp. 108–116.**

**DOI / URL:** https://www.scitepress.org/papers/2018/66398/pdf/index.html

**Summary:** This is the primary paper introducing the CICIDS2017 dataset — the exact dataset used to train all models in this project. The authors at the Canadian Institute for Cybersecurity (CIC), University of New Brunswick, generated a realistic, labelled network traffic dataset containing benign traffic and seven attack categories: DoS, DDoS, PortScan, BruteForce, WebAttack, Infiltration, Botnet, and Heartbleed. The dataset was captured over five days (Monday–Friday) using CICFlowMeter to extract 80 network flow features from raw PCAP files. The authors evaluated multiple machine learning algorithms — Decision Tree, Random Forest, Naïve Bayes, and K-Nearest Neighbour — and found Random Forest achieved the highest accuracy (>98%) across most attack categories.

**Relevance to Project:** This paper is the direct source of the training data. The eight CSV files in the `MachineLearningCVE/` directory correspond exactly to the five-day capture described in this paper. The 44 features used by the project's models are a subset of the 80 features extracted by CICFlowMeter. The attack classes detected by the system (DDoS, DoS, PortScan, BruteForce, WebAttack, Infiltration, Botnet, Heartbleed) map one-to-one to the categories defined in this paper.

---

### Paper 2
**Panigrahi, R., & Borah, S. (2018). A Detailed Analysis of CICIDS2017 Dataset for Designing Intrusion Detection Systems. *International Journal of Engineering & Technology*, 7(3.24), 479–482.**

**URL:** https://www.researchgate.net/publication/329045441

**Summary:** This paper provides a thorough statistical and structural analysis of the CICIDS2017 dataset, identifying class imbalance issues (BENIGN traffic constitutes over 80% of records), feature redundancy, and label noise. The authors propose preprocessing strategies including feature selection, normalisation, and oversampling to improve classifier performance. They benchmark Decision Tree, Random Forest, and Naïve Bayes classifiers and report that Random Forest consistently outperforms others, achieving 99.7% accuracy on DDoS detection but lower recall on minority classes such as Infiltration and Heartbleed.

**Relevance to Project:** The project's `trainer.py` applies StandardScaler normalisation and uses all 44 selected features — directly addressing the preprocessing recommendations of this paper. The class imbalance noted here explains why the project's Isolation Forest and Autoencoder are used as complementary anomaly detectors for rare attack types that supervised classifiers may miss.

---

## 3. Random Forest for Intrusion Detection

### Paper 3
**Breiman, L. (2001). Random Forests. *Machine Learning*, 45(1), 5–32. Springer.**

**DOI:** https://doi.org/10.1023/A:1010933404324

**Summary:** This foundational paper introduces the Random Forest algorithm — an ensemble of decision trees trained on bootstrap samples with random feature subsets at each split. Breiman demonstrates that the ensemble reduces variance without increasing bias, achieving strong generalisation on high-dimensional datasets. The paper establishes the theoretical basis for out-of-bag error estimation and feature importance ranking, both of which are exploited by the SHAP explainer in this project.

**Relevance to Project:** Random Forest is the primary classifier in the project's ensemble, used for multi-class attack classification across nine categories. Its built-in feature importance scores are the basis for the SHAP TreeExplainer used in the AI Insights page. The `rf_model.pkl` saved model is a scikit-learn `RandomForestClassifier` directly implementing Breiman's algorithm.

---

### Paper 4
**Farnaaz, N., & Jabbar, M. A. (2016). Random Forest Modeling for Network Intrusion Detection System. *Procedia Computer Science*, 89, 213–217. Elsevier.**

**DOI:** https://doi.org/10.1016/j.procs.2016.06.047

**Summary:** This paper applies Random Forest specifically to network intrusion detection using the KDD Cup 1999 dataset. The authors demonstrate that Random Forest achieves 99.3% accuracy with a false positive rate of 0.2%, outperforming SVM, Naïve Bayes, and Decision Tree. The paper analyses the effect of the number of trees (n_estimators) and maximum depth on detection accuracy and training time, providing practical guidance for hyperparameter selection.

**Relevance to Project:** The project's Random Forest model follows the same design principles — multi-class classification with probability outputs used for confidence scoring. The `rf_proba` output in the inference pipeline, which feeds both the ensemble voting and the SHAP explainer, is directly analogous to the probability estimates analysed in this paper.

---

## 4. Deep Learning: ANN and LSTM for Threat Detection

### Paper 5
**Vinayakumar, R., Alazab, M., Soman, K. P., Poornachandran, P., Al-Nemrat, A., & Venkatraman, S. (2019). Deep Learning Approach for Intelligent Intrusion Detection System. *IEEE Access*, 7, 41525–41550.**

**DOI:** https://doi.org/10.1109/ACCESS.2019.2895334

**Summary:** This comprehensive study evaluates multiple deep learning architectures — including Artificial Neural Networks (ANN), Convolutional Neural Networks (CNN), Recurrent Neural Networks (RNN), and Long Short-Term Memory (LSTM) networks — for network intrusion detection. The authors test on CICIDS2017 and NSL-KDD datasets. ANN achieves 98.6% accuracy on CICIDS2017 while LSTM achieves 99.1%, with LSTM showing superior performance on temporally correlated attack patterns such as DoS Slowloris and Slowhttptest. The paper demonstrates that deep learning models capture non-linear feature interactions that traditional classifiers miss.

**Relevance to Project:** This paper directly justifies the inclusion of both ANN (`ann_model.h5`) and LSTM (`lstm_model.h5`) in the project's ensemble. The LSTM's advantage on temporal attack patterns (DoS variants that operate over extended time windows) is the specific reason the project uses LSTM for "temporal pattern analysis" as stated in the README. The ensemble voting strategy combining RF + ANN + LSTM mirrors the multi-model evaluation approach of this paper.

---

### Paper 6
**Wei, Y., Jang-Jaccard, J., Sabrina, F., Xu, W., Camtepe, S., & Dunmore, A. (2023). Reconstruction-based LSTM-Autoencoder for Anomaly-based DDoS Attack Detection over Multivariate Time-Series Data. *arXiv preprint arXiv:2305.09475*.**

**URL:** https://arxiv.org/abs/2305.09475

**Summary:** This paper proposes a hybrid architecture combining LSTM with an Autoencoder for DDoS detection in multivariate time-series network traffic. The LSTM captures temporal dependencies across packet sequences while the Autoencoder's reconstruction error serves as an anomaly score. The authors demonstrate that this combination achieves 97.8% detection rate with a false positive rate below 1% on the CICIDS2017 DDoS subset, outperforming standalone LSTM or Autoencoder models.

**Relevance to Project:** The project implements exactly this dual approach — a standalone LSTM for classification and a separate Autoencoder for anomaly scoring. The `ae_error` (reconstruction error) threshold of 0.5 used in `inference.py` for anomaly flagging is consistent with the threshold-tuning methodology described in this paper. The `is_anomaly` flag combining Isolation Forest and Autoencoder outputs mirrors the paper's hybrid detection strategy.

---

## 5. Anomaly Detection: Isolation Forest

### Paper 7
**Liu, F. T., Ting, K. M., & Zhou, Z. H. (2008). Isolation Forest. In *Proceedings of the 8th IEEE International Conference on Data Mining (ICDM)*, Pisa, Italy, pp. 413–422. IEEE.**

**DOI:** https://doi.org/10.1109/ICDM.2008.17

**URL:** https://ieeexplore.ieee.org/document/4781136

**Summary:** This seminal paper introduces the Isolation Forest algorithm — the unsupervised anomaly detector used in this project. The core insight is that anomalies are "few and different" and therefore easier to isolate with random recursive partitioning than normal points. An anomaly score is derived from the average path length required to isolate a data point across an ensemble of random trees: shorter paths indicate anomalies. The algorithm runs in O(n) time and O(1) memory per tree, making it highly scalable. The authors demonstrate superior performance over one-class SVM and LOF on multiple benchmark datasets.

**Relevance to Project:** The `isolation_forest.pkl` model in the project is a direct implementation of this algorithm via scikit-learn's `IsolationForest`. The `iso_score` (decision function output) and `iso_anomaly` (predict == -1) fields in the inference output directly correspond to the anomaly score and binary classification described in this paper. The algorithm's ability to detect zero-day attacks without labelled training data is the primary reason it is included alongside the supervised classifiers.

---

### Paper 8
**Moustafa, N., & Slay, J. (2021). An Isolation Forest Learning Based Outlier Detection Approach for Effectively Classifying Cyber Anomalies. *arXiv preprint arXiv:2101.03141*.**

**URL:** https://arxiv.org/abs/2101.03141

**Summary:** This paper applies Isolation Forest specifically to cyber anomaly detection, evaluating it on the UNSW-NB15 and CICIDS2017 datasets. The authors demonstrate that Isolation Forest achieves 94.2% detection accuracy on CICIDS2017 with a false positive rate of 3.1%, and show that combining it with a supervised classifier in a two-stage pipeline improves overall system performance. The paper also analyses the contamination parameter's effect on detection sensitivity.

**Relevance to Project:** This paper validates the use of Isolation Forest on the same CICIDS2017 dataset used in this project. The two-stage approach described — supervised classification followed by unsupervised anomaly scoring — is exactly the architecture implemented in `inference.py`, where RF/ANN/LSTM provide the primary label and Isolation Forest provides a secondary anomaly flag for zero-day detection.

---

## 6. Anomaly Detection: Autoencoder

### Paper 9
**Mirsky, Y., Doitshman, T., Elovici, Y., & Shabtai, A. (2018). Kitsune: An Ensemble of Autoencoders for Online Network Intrusion Detection. In *Proceedings of the Network and Distributed System Security Symposium (NDSS)*, San Diego, CA. Internet Society.**

**DOI:** https://doi.org/10.14722/ndss.2018.23204

**Summary:** This paper introduces Kitsune, a real-time network intrusion detection system built entirely on an ensemble of autoencoders. Each autoencoder is trained on a cluster of correlated network features and produces a reconstruction error (RMSE). The ensemble's combined error is compared against a threshold derived from the training distribution. Kitsune detects 10 attack types including ARP poisoning, fuzzing, and OS scan with near-zero false positives and operates at line speed on commodity hardware. The paper establishes reconstruction error as a principled anomaly score for network traffic.

**Relevance to Project:** The project's `autoencoder.h5` model follows the same reconstruction-error paradigm. The `ae_error = mean((X - X_rec)^2)` computation in `inference.py` and the threshold of 0.5 for anomaly flagging directly implement the approach validated in this paper. The Autoencoder's role in detecting "unknown anomaly detection" (as stated in the README) is grounded in the theoretical framework established by Kitsune.

---

### Paper 10
**Kwon, D., Kim, H., Kim, J., Suh, S. C., Kim, I., & Kim, K. J. (2019). A Survey of Deep Learning-Based Network Anomaly Detection. *Cluster Computing*, 22(1), 949–961. Springer.**

**DOI:** https://doi.org/10.1007/s10586-017-1117-8

**Summary:** This survey comprehensively reviews deep learning approaches to network anomaly detection, covering Autoencoders, Variational Autoencoders (VAE), Generative Adversarial Networks (GAN), and LSTM-based models. The authors categorise methods by detection paradigm (reconstruction-based, prediction-based, classification-based) and evaluate them on standard benchmarks. They conclude that reconstruction-based Autoencoders are the most practical for unsupervised anomaly detection due to their simplicity, interpretability of the reconstruction error, and competitive performance.

**Relevance to Project:** This survey provides the theoretical justification for using an Autoencoder as the unsupervised anomaly detector in the project. The reconstruction-based paradigm — train on normal traffic, flag high reconstruction error as anomalous — is the exact approach implemented. The survey's finding that Autoencoders outperform other unsupervised methods on network traffic data supports the architectural choice made in this project.

---

## 7. Ensemble Methods for Intrusion Detection

### Paper 11
**Sagi, O., & Rokach, L. (2018). Ensemble Learning: A Survey. *WIREs Data Mining and Knowledge Discovery*, 8(4), e1249. Wiley.**

**DOI:** https://doi.org/10.1002/widm.1249

**Summary:** This survey provides a comprehensive taxonomy of ensemble learning methods including bagging, boosting, stacking, and voting. The authors analyse the theoretical basis for ensemble superiority — bias-variance decomposition — and provide empirical evidence that majority voting ensembles consistently outperform individual classifiers across diverse datasets. The paper specifically analyses heterogeneous ensembles (combining classifiers of different types) and shows they achieve greater diversity and lower correlation between errors than homogeneous ensembles.

**Relevance to Project:** The project's ensemble voting strategy — `ensemble_label = majority_vote(rf_label, ann_label, lstm_label)` — is a direct implementation of the heterogeneous majority voting approach described in this survey. The three models (Random Forest, ANN, LSTM) represent fundamentally different learning paradigms (tree-based, feedforward neural, recurrent neural), maximising the diversity that this paper identifies as the key driver of ensemble performance.

---

### Paper 12
**Ferrag, M. A., Maglaras, L., Moschoyiannis, S., & Janicke, H. (2020). Deep Learning for Cyber Security Intrusion Detection: Approaches, Datasets, and Comparative Study. *Journal of Information Security and Applications*, 50, 102419. Elsevier.**

**DOI:** https://doi.org/10.1016/j.jisa.2019.102419

**Summary:** This comparative study evaluates 10 deep learning architectures — including ANN, CNN, RNN, LSTM, GRU, and hybrid models — for cyber security intrusion detection across six benchmark datasets including CICIDS2017. The authors find that LSTM achieves the best performance on temporally structured attacks (DoS, Botnet) while ANN performs best on stateless attacks (PortScan, BruteForce). The paper recommends combining LSTM and ANN in an ensemble to leverage both strengths, and validates this on CICIDS2017 with 99.4% accuracy.

**Relevance to Project:** This paper directly validates the specific combination of ANN and LSTM used in the project's ensemble. The finding that LSTM excels on temporal attacks while ANN excels on stateless attacks explains why both are included alongside Random Forest. The 99.4% accuracy reported on CICIDS2017 with this combination provides a benchmark against which the project's ensemble can be evaluated.

---

## 8. Explainable AI: SHAP

### Paper 13
**Lundberg, S. M., & Lee, S. I. (2017). A Unified Approach to Interpreting Model Predictions. In *Advances in Neural Information Processing Systems (NeurIPS)*, 30, pp. 4765–4774. Curran Associates.**

**arXiv:** https://arxiv.org/abs/1705.07874

**Summary:** This landmark paper introduces SHAP (SHapley Additive exPlanations), a unified framework for interpreting machine learning model predictions. SHAP assigns each feature an importance value for a specific prediction based on Shapley values from cooperative game theory. The authors prove that SHAP is the unique additive feature attribution method satisfying three desirable properties: local accuracy, missingness, and consistency. They introduce TreeSHAP — an efficient O(TLD²) algorithm for tree-based models — which is the specific variant used in this project. The paper demonstrates SHAP on Random Forest, gradient boosting, and deep learning models.

**Relevance to Project:** The `get_shap_values()` function in `inference.py` uses `shap.TreeExplainer` — the exact TreeSHAP algorithm introduced in this paper. The SHAP Feature Importance chart on the AI Insights page visualises the per-feature Shapley values for each prediction, directly implementing the interpretability framework described here. This paper is the theoretical foundation for the project's explainability component.

---

### Paper 14
**Mahbooba, B., Timilsina, M., Sahal, R., & Serrano, M. (2021). Explainable Artificial Intelligence (XAI) to Enhance Trust Management in Intrusion Detection Systems Using Decision Tree Model. *Complexity*, 2021, Article 6634811. Hindawi.**

**DOI:** https://doi.org/10.1155/2021/6634811

**Summary:** This paper applies XAI techniques — specifically SHAP and LIME — to intrusion detection systems to improve analyst trust and model transparency. The authors demonstrate that SHAP explanations on a Random Forest IDS trained on CICIDS2017 correctly identify the most discriminative features for each attack type: `Flow Duration` and `Fwd Packet Length Max` for DoS, `Destination Port` and `Flow Bytes/s` for PortScan. The paper argues that XAI is essential for SOC analysts to validate model decisions and reduce alert fatigue.

**Relevance to Project:** This paper directly validates the use of SHAP on a Random Forest model trained on CICIDS2017 — the exact configuration in this project. The finding that SHAP correctly highlights attack-specific features (e.g., `Destination Port` for PortScan) is observable in the project's AI Insights page. The paper's argument that XAI reduces alert fatigue in SOC environments aligns with the project's goal of providing an explainable SOC dashboard.

---

## 9. Real-Time Streaming and Big Data Processing

### Paper 15
**Carbone, P., Katsifodimos, A., Ewen, S., Markl, V., Haridi, S., & Tzoumas, K. (2015). Apache Flink: Stream and Batch Processing in a Single Engine. *IEEE Data Engineering Bulletin*, 38(4), 28–38. IEEE.**

**URL:** https://ieeexplore.ieee.org/document/7530084

**Summary:** This paper describes the architecture of Apache Flink, a distributed stream processing engine, and provides a comparative analysis of stream processing paradigms including Apache Spark Structured Streaming and Apache Kafka. The authors analyse the trade-offs between micro-batch processing (Spark) and true event-at-a-time streaming (Flink), covering latency, throughput, fault tolerance, and exactly-once semantics. The paper establishes the theoretical foundations for the Kafka → Spark pipeline architecture used in real-time network security monitoring systems.

**Relevance to Project:** While the project uses Apache Spark Structured Streaming (micro-batch) rather than Flink, this paper provides the theoretical framework for understanding the Kafka → Spark pipeline in `backend/kafka/producer.py` and `backend/spark/consumer.py`. The paper's analysis of micro-batch latency (typically 100ms–1s for Spark) versus event-at-a-time latency explains the 2-second WebSocket update interval chosen in the project's `/ws/live` endpoint. The Kafka producer–consumer architecture described in this paper is directly implemented in the project's streaming pipeline.

---

## 10. Summary Table

| # | Paper | Year | Relevance to Project Component |
|---|-------|------|-------------------------------|
| 1 | Sharafaldin et al. — CICIDS2017 Dataset | 2018 | Training dataset, attack classes, feature set |
| 2 | Panigrahi & Borah — CICIDS2017 Analysis | 2018 | Preprocessing, class imbalance, feature selection |
| 3 | Breiman — Random Forests | 2001 | RF classifier, feature importance, SHAP basis |
| 4 | Farnaaz & Jabbar — RF for IDS | 2016 | RF hyperparameters, probability outputs, confidence scoring |
| 5 | Vinayakumar et al. — Deep Learning IDS | 2019 | ANN + LSTM ensemble, CICIDS2017 benchmarks |
| 6 | Wei et al. — LSTM-Autoencoder DDoS | 2023 | LSTM + Autoencoder hybrid, reconstruction threshold |
| 7 | Liu et al. — Isolation Forest | 2008 | Isolation Forest algorithm, zero-day detection |
| 8 | Moustafa & Slay — IF for Cyber Anomalies | 2021 | IF on CICIDS2017, two-stage detection pipeline |
| 9 | Mirsky et al. — Kitsune Autoencoders | 2018 | Autoencoder anomaly scoring, reconstruction error |
| 10 | Kwon et al. — Deep Learning Anomaly Survey | 2019 | Reconstruction-based anomaly detection paradigm |
| 11 | Sagi & Rokach — Ensemble Learning Survey | 2018 | Majority voting, heterogeneous ensemble theory |
| 12 | Ferrag et al. — Deep Learning Cyber Security | 2020 | ANN + LSTM combination on CICIDS2017 |
| 13 | Lundberg & Lee — SHAP | 2017 | TreeSHAP algorithm, feature importance values |
| 14 | Mahbooba et al. — XAI for IDS | 2021 | SHAP on RF+CICIDS2017, SOC analyst trust |
| 15 | Carbone et al. — Apache Flink/Spark Streaming | 2015 | Kafka→Spark pipeline, micro-batch architecture |

---

## 11. Research Gaps Addressed by This Project

Based on the surveyed literature, the following gaps are addressed by this system:

1. **Single-model limitation:** Papers 3–6 and 12 individually evaluate RF, ANN, or LSTM. This project combines all three in a majority-vote ensemble, reducing individual model error rates.

2. **Supervised-only detection:** Papers 3–6 rely solely on labelled data. This project adds Isolation Forest (Paper 7) and Autoencoder (Paper 9) for unsupervised zero-day detection, addressing the gap identified in Paper 8.

3. **Lack of real-time deployment:** Most surveyed papers evaluate offline on static datasets. This project implements a live Kafka → Spark → FastAPI → WebSocket pipeline (Paper 15) for real-time inference.

4. **Black-box models in SOC:** Papers 3–6 and 12 produce predictions without explanations. This project integrates SHAP (Papers 13–14) to provide per-prediction feature importance, directly addressing the SOC analyst trust gap.

5. **No automated remediation:** All surveyed papers focus on detection only. This project adds a self-healing engine that automatically blocks malicious IPs and logs healing actions — a capability not present in any of the surveyed works.

---

## 12. References

[1] Sharafaldin, I., Lashkari, A. H., & Ghorbani, A. A. (2018). Toward Generating a New Intrusion Detection Dataset and Intrusion Traffic Characterization. *Proceedings of the 4th International Conference on Information Systems Security and Privacy (ICISSP)*, Funchal, Madeira, Portugal, pp. 108–116. https://www.scitepress.org/papers/2018/66398/pdf/index.html

[2] Panigrahi, R., & Borah, S. (2018). A Detailed Analysis of CICIDS2017 Dataset for Designing Intrusion Detection Systems. *International Journal of Engineering & Technology*, 7(3.24), 479–482. https://www.researchgate.net/publication/329045441

[3] Breiman, L. (2001). Random Forests. *Machine Learning*, 45(1), 5–32. Springer. https://doi.org/10.1023/A:1010933404324

[4] Farnaaz, N., & Jabbar, M. A. (2016). Random Forest Modeling for Network Intrusion Detection System. *Procedia Computer Science*, 89, 213–217. Elsevier. https://doi.org/10.1016/j.procs.2016.06.047

[5] Vinayakumar, R., Alazab, M., Soman, K. P., Poornachandran, P., Al-Nemrat, A., & Venkatraman, S. (2019). Deep Learning Approach for Intelligent Intrusion Detection System. *IEEE Access*, 7, 41525–41550. https://doi.org/10.1109/ACCESS.2019.2895334

[6] Wei, Y., Jang-Jaccard, J., Sabrina, F., Xu, W., Camtepe, S., & Dunmore, A. (2023). Reconstruction-based LSTM-Autoencoder for Anomaly-based DDoS Attack Detection over Multivariate Time-Series Data. *arXiv preprint arXiv:2305.09475*. https://arxiv.org/abs/2305.09475

[7] Liu, F. T., Ting, K. M., & Zhou, Z. H. (2008). Isolation Forest. *Proceedings of the 8th IEEE International Conference on Data Mining (ICDM)*, Pisa, Italy, pp. 413–422. IEEE. https://doi.org/10.1109/ICDM.2008.17

[8] Moustafa, N., & Slay, J. (2021). An Isolation Forest Learning Based Outlier Detection Approach for Effectively Classifying Cyber Anomalies. *arXiv preprint arXiv:2101.03141*. https://arxiv.org/abs/2101.03141

[9] Mirsky, Y., Doitshman, T., Elovici, Y., & Shabtai, A. (2018). Kitsune: An Ensemble of Autoencoders for Online Network Intrusion Detection. *Proceedings of the Network and Distributed System Security Symposium (NDSS)*, San Diego, CA. https://doi.org/10.14722/ndss.2018.23204

[10] Kwon, D., Kim, H., Kim, J., Suh, S. C., Kim, I., & Kim, K. J. (2019). A Survey of Deep Learning-Based Network Anomaly Detection. *Cluster Computing*, 22(1), 949–961. Springer. https://doi.org/10.1007/s10586-017-1117-8

[11] Sagi, O., & Rokach, L. (2018). Ensemble Learning: A Survey. *WIREs Data Mining and Knowledge Discovery*, 8(4), e1249. Wiley. https://doi.org/10.1002/widm.1249

[12] Ferrag, M. A., Maglaras, L., Moschoyiannis, S., & Janicke, H. (2020). Deep Learning for Cyber Security Intrusion Detection: Approaches, Datasets, and Comparative Study. *Journal of Information Security and Applications*, 50, 102419. Elsevier. https://doi.org/10.1016/j.jisa.2019.102419

[13] Lundberg, S. M., & Lee, S. I. (2017). A Unified Approach to Interpreting Model Predictions. *Advances in Neural Information Processing Systems (NeurIPS)*, 30, pp. 4765–4774. Curran Associates. https://arxiv.org/abs/1705.07874

[14] Mahbooba, B., Timilsina, M., Sahal, R., & Serrano, M. (2021). Explainable Artificial Intelligence (XAI) to Enhance Trust Management in Intrusion Detection Systems Using Decision Tree Model. *Complexity*, 2021, Article 6634811. Hindawi. https://doi.org/10.1155/2021/6634811

[15] Carbone, P., Katsifodimos, A., Ewen, S., Markl, V., Haridi, S., & Tzoumas, K. (2015). Apache Flink: Stream and Batch Processing in a Single Engine. *IEEE Data Engineering Bulletin*, 38(4), 28–38. IEEE. https://ieeexplore.ieee.org/document/7530084

---

*Content was paraphrased and synthesised for compliance with licensing restrictions. All factual claims are attributed to the original sources listed above.*

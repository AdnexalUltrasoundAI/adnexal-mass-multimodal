window.__AI_SAMPLE_LEVEL_DATA__ = [
  {
    "index": 53,
    "patient_id": "02-1-0130",
    "true_label": 0,
    "pred_label": 0,
    "true_label_name": "Benign",
    "pred_label_name": "Benign",
    "correct": true,
    "confidence": 0.9998928904533386,
    "probabilities": [
      0.9998928904533386,
      3.245236075599678e-05,
      7.461233326466754e-05
    ],
    "b_image_path": "US/02-1-0130/DICOM_20240123_100925_3.png",
    "pw_image_path": "US/02-1-0130/DICOM_20240123_100925_4.png",
    "cam": {
      "b_image": {
        "plot_path": "prediction/image/idx53_02-1-0130_b_image_cam.png"
      },
      "pw_image": {
        "plot_path": "prediction/image/idx53_02-1-0130_pw_image_cam.png"
      }
    },
    "group_distribution": {
      "B": {
        "count": 45,
        "abs_shap_sum": 0.14280221424996853,
        "max_rank": 1,
        "count_ratio": 0.9,
        "mean_abs_shap": 0.0031733825388881895
      },
      "PW": {
        "count": 4,
        "abs_shap_sum": 0.07077451189979911,
        "max_rank": 2,
        "count_ratio": 0.08,
        "mean_abs_shap": 0.017693627974949777
      },
      "AgeMeno": {
        "count": 1,
        "abs_shap_sum": 0.002451962558552623,
        "max_rank": 10,
        "count_ratio": 0.02,
        "mean_abs_shap": 0.002451962558552623
      }
    },
    "group_ranking_by_abs_shap_sum": [
      "B",
      "PW",
      "AgeMeno"
    ],
    "benign_probs": [
      0.0012847468024119735,
      0.0002952906652353704,
      0.0032859283965080976,
      0.9921485185623169,
      0.0027884149458259344,
      0.000197084344108589
    ]
  },
  {
    "index": 441,
    "patient_id": "02-R-0613",
    "true_label": 1,
    "pred_label": 1,
    "true_label_name": "Borderline",
    "pred_label_name": "Borderline",
    "correct": true,
    "confidence": 0.7928642902482347,
    "probabilities": [
      0.034597139805555344,
      0.9504424929618835,
      0.01496041752398014
    ],
    "b_image_path": "US/02-R-0613/B/1.2.826.0.1.3680043.2.461.15106592.4069580789_00.png",
    "pw_image_path": "US/02-R-0613/PW/1.2.826.0.1.3680043.2.461.15106592.2651627979_00.png",
    "cam": {
      "b_image": {
        "plot_path": "prediction/image/idx441_02-R-0613_b_image_cam.png"
      },
      "pw_image": {
        "plot_path": "prediction/image/idx441_02-R-0613_pw_image_cam.png"
      }
    },
    "group_distribution": {
      "PW": {
        "count": 5,
        "abs_shap_sum": 0.5203224569559097,
        "max_rank": 1,
        "count_ratio": 0.1,
        "mean_abs_shap": 0.10406449139118194
      },
      "B": {
        "count": 45,
        "abs_shap_sum": 0.31964425556361675,
        "max_rank": 2,
        "count_ratio": 0.9,
        "mean_abs_shap": 0.007103205679191483
      }
    },
    "group_ranking_by_abs_shap_sum": [
      "PW",
      "B"
    ],
    "benign_probs": [
      0.9730956554412842,
      0.012392901815474033,
      0.007546256296336651,
      0.0028926196973770857,
      0.0019515252206474543,
      0.0021210915874689817
    ]
  },
  {
    "index": 482,
    "patient_id": "02-R-0643",
    "true_label": 2,
    "pred_label": 2,
    "true_label_name": "Malignant",
    "pred_label_name": "Malignant",
    "correct": true,
    "confidence": 0.8673319114541324,
    "probabilities": [
      0.011814316734671593,
      0.01593359373509884,
      0.9722521305084229
    ],
    "b_image_path": "US/02-R-0643/B/1.2.826.0.1.3680043.2.461.15149589.2030174023_00.png",
    "pw_image_path": "US/02-R-0643/PW/1.2.826.0.1.3680043.2.461.15149589.4137883831_00.png",
    "cam": {
      "b_image": {
        "plot_path": "prediction/image/idx482_02-R-0643_b_image_cam.png"
      },
      "pw_image": {
        "plot_path": "prediction/image/idx482_02-R-0643_pw_image_cam.png"
      }
    },
    "group_distribution": {
      "PW": {
        "count": 6,
        "abs_shap_sum": 0.6005450263619423,
        "max_rank": 1,
        "count_ratio": 0.12,
        "mean_abs_shap": 0.10009083772699039
      },
      "B": {
        "count": 44,
        "abs_shap_sum": 0.2660471498966217,
        "max_rank": 4,
        "count_ratio": 0.88,
        "mean_abs_shap": 0.00604652613401413
      }
    },
    "group_ranking_by_abs_shap_sum": [
      "PW",
      "B"
    ],
    "benign_probs": [
      0.9888606667518616,
      5.414386760094203e-05,
      0.001797885517589748,
      0.0002676751173567027,
      0.0006497850408777595,
      0.008369752205908298
    ]
  }
];

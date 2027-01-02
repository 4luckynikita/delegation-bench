# Shared fan sensor trial

A custom supervisor chose which of the existing fan app’s sensor curves to apply to both fans. It kept the 40–90°C ramp. A sustained 6°C lead for ten readings and a 50-second dwell limited switching. The known GPU workload broke a near tie at launch. During a cool, low-power stretch it requested that the app quit normally, returning control to macOS. A short-lived server process restored the original preset on disconnect. Normal completion and killing the command sender both returned the original preset with both fans back in mode 1 in idle tests. No raw controller writes or forced fan stops.

The initial observation was different from the test baseline. With the app open, the machine reported mode 3, zero targets and stationary fans even as GPU readings reached about 90°C. The modes changed to 0 and the fans began moving. I stopped the workload, relaunched the app and verified sustained mode 1 with moving fans before comparing curves. The saved preset alone was a poor indicator of actual control.

Each trial replayed the same three Nano requests. Each produced 4,096 tokens, with 4,211, 562 and zero cached prompt tokens respectively. They are load generators. Output truncation here is intentional and unrelated to coding scores.

| Measurement | Existing split | Shared GPU |
|---|---:|---:|
| GPU proxy just before load | 36.2°C | 34.1°C |
| GPU median during seconds 60–120 | 86.9°C | 85.7°C |
| Fan 0 / fan 1 median RPM during seconds 60–120 | 4,910 / 3,411 | 4,918 / 5,324 |
| System power median during seconds 60–120 | 103.9 W | 97.3 W |
| GPU median during seconds 120–170 | 82.0°C | 82.0°C |
| Peak sampled GPU average | 91.45°C | 90.61°C |
| Total output / generation seconds | 70.27 tok/s | 70.62 tok/s |
| Wall time for three calls | 176.4 s | 175.5 s |

There was one trial per condition, in the order shown. Both fans reached 95% of rated speed together about 89 seconds into the shared trial. The second fan never reached 95% on the split trial. The higher fan speed produced no clear late temperature advantage. The shared trial started cooler and power differed. No sustained CPU-dominant phase tested the switch in the other direction. Both runs reported nominal macOS thermal pressure throughout load.

The temperature columns are averages across selected CPU and GPU sensor keys, which can differ from the fan app’s averages. RPM does not measure airflow. Mode numbers are observations from a private interface. A comparison with a previous day's split run (81.7°C second-minute median at 96.1 W) cannot isolate the effect of the intake covering. Both current trials used the same covering. No ambient temperature, noise or airflow measurement was available.

In seconds 120–170 the previous day's split run measured 82.3°C GPU at 101.3 W versus 82.0°C at 97.3 W this time. There is no consistent temperature increase across those two windows. A comparison with and without the covering under matched conditions is still needed.

After the shared trial, the controller released control to macOS around 70 seconds after generation ended. Both fans were stopped at about 102 seconds. The original split configuration was restored and both fans spun up again. This was one idle transition. The trial does not establish reliable behavior across restarts or sleep.

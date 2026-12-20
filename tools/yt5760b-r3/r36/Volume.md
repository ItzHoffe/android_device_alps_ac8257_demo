# Media volume comparison

The saved XYAuto tone has DSP parameter 0x000a at 0x000ec1ce. The original slider position and equivalent acoustic level were not recorded. R35 and R36 use the same yt5760b-media.jar as R23B (SHA-256 9166a06607a5d750afc0bc117a3f91b295042d3dae8a8120b63dd825233a5bd3). The helper scales the captured parameter by the media index. Both the speaker and wired-headphone media curves have points (1,-58), (20,-40), (60,-17), (100,0) in dB. R22 playback logs showed the headphone route at 7/15 with PCM running and the amp enabled.

| Step | Android nominal curve | DSP relative to captured tone | Estimated additional attenuation if gain is linear |
| --- | ---: | ---: | ---: |
| 5/15 | -32.5 dB | 33% | -9.5 dB |
| 7/15 | -25.1 dB | 47% | -6.6 dB |
| 10/15 | -14.5 dB | 67% | -3.5 dB |
| 15/15 | 0 dB | 100% | 0 dB |

These are code-derived estimates and cannot establish the acoustic difference from factory firmware. No audio changes in R36. Compare a matched, low-level local test track and the same route at safe levels before changing the curve. Verify mute, the first audible step and wake behavior after any later adjustment. A quieter maximum would require a separate check of source gain, mixer routing and the factory DSP ceiling.

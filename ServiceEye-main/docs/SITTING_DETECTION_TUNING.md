# Sitting Detection Tuning Guide

## Current Settings (Balanced)

### Minimum Size
```python
min_size_ratio = 0.025  # Person must be at least 2.5% of frame
```
- **Too low** (< 0.02): Detects small/distant people, may include faces only
- **Too high** (> 0.04): Misses people at distance
- **Recommended**: 0.025 - 0.03

### Keypoint Confidence
```python
has_shoulders = kpts[5][2] > 0.18  # Confidence threshold
```
- **Too low** (< 0.15): Detects partial/unclear poses, more false positives
- **Too high** (> 0.25): Misses people with partial occlusion
- **Recommended**: 0.18 - 0.20

### Torso Compression Ratio
```python
is_sitting = torso_ratio < 0.42  # Compressed torso indicates sitting
```
- **Too low** (< 0.35): Only very compressed poses (strict)
- **Too high** (> 0.50): Standing people detected as sitting
- **Recommended**: 0.40 - 0.45

### Aspect Ratio (Width/Height)
```python
is_sitting = aspect_ratio > 0.7  # Wide bounding box indicates sitting
```
- **Too low** (< 0.65): Standing people detected as sitting
- **Too high** (> 0.80): Misses some sitting poses
- **Recommended**: 0.70 - 0.75

### Dwell Time Filter
```python
has_people = sum(table['detection_history']) >= 9  # 9 out of 15 frames
```
- **Too low** (< 7): Quick flickers trigger sessions
- **Too high** (> 12): Slow to detect, people must stay very still
- **Recommended**: 9 - 10 (60-67%)

## Common Issues & Solutions

### Issue: Standing people detected as sitting
**Symptoms**: Everyone appears to be sitting
**Solution**: 
- Increase aspect ratio threshold (0.7 → 0.75)
- Decrease torso ratio threshold (0.42 → 0.38)
- Increase keypoint confidence (0.18 → 0.20)

### Issue: Sitting people not detected
**Symptoms**: People sitting but table shows empty
**Solution**:
- Decrease aspect ratio threshold (0.7 → 0.65)
- Increase torso ratio threshold (0.42 → 0.45)
- Decrease keypoint confidence (0.18 → 0.15)
- Decrease dwell time (9 → 8 frames)

### Issue: Flickering (table occupied/empty rapidly)
**Symptoms**: Table status changes too quickly
**Solution**:
- Increase dwell time threshold (9 → 11 frames)
- Increase minimum size ratio (0.025 → 0.03)

### Issue: Slow detection
**Symptoms**: Takes too long to detect sitting
**Solution**:
- Decrease dwell time threshold (9 → 7 frames)
- Decrease keypoint confidence (0.18 → 0.15)

## Testing Tips

1. **Watch the video feed**: Look at the bounding boxes
   - Green box = Detected as sitting ✓
   - Gray box = Detected as standing
   
2. **Check the logs**: Look for detection patterns
   ```
   🍽️ Table 1: Food items=0, Frames with food=0/15, Served=False
   ```

3. **Test different poses**:
   - Sitting upright
   - Leaning forward
   - Leaning back
   - Side view
   - Partially occluded

4. **Test different distances**:
   - Close to camera
   - Far from camera
   - Different table positions

## Quick Adjustment Workflow

1. **Start with current balanced settings**
2. **Test with real scenarios**
3. **If too sensitive** (false positives):
   - Increase aspect_ratio by 0.05
   - Decrease torso_ratio by 0.03
4. **If not sensitive enough** (false negatives):
   - Decrease aspect_ratio by 0.05
   - Increase torso_ratio by 0.03
5. **Repeat until satisfied**

## File Location
All settings are in: `src/api/detection_stream.py`
Search for: "Calculate bounding box dimensions"

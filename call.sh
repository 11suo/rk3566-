#!/bin/bash
# RK3566开发板双向音视频传输（修复音频语法错误）
# 视频：发送→5001端口，接收→5000端口
# 音频：发送→5003端口，接收→5002端口
PEER_IP="192.168.70.159"        # 对方开发板IP
LOCAL_VIDEO_DEV="/dev/video0"    # 本地摄像头设备
AUDIO_OUTPUT="plughw:0,0"       # 外接音箱的ALSA设备节点（plughw提供格式转换）

# 清理旧进程（避免残留进程占用设备）
sudo pkill -9 gst-launch-1.0 >/dev/null 2>&1 
sudo fuser -vk $LOCAL_VIDEO_DEV 2>/dev/null        
sleep 1   # 等待资源释放

# 1. 发送本地视频（保持原视频逻辑，确保管道连贯）
echo "[视频] 发送本地摄像头到 ${PEER_IP}:5001..."
gst-launch-1.0 -e -v \
  v4l2src device=$LOCAL_VIDEO_DEV ! \
  video/x-raw,width=640,height=480,framerate=15/1 ! \
  autovideoconvert ! \
  x264enc tune=zerolatency bitrate=500 speed-preset=ultrafast ! \
  h264parse config-interval=1 ! \
  rtph264pay pt=96 config-interval=1 ! \
  udpsink host=$PEER_IP port=5001 sync=false &
VIDEO_SEND_PID=$!    

# 2. 发送本地音频
echo "[音频] 发送本地音频到 ${PEER_IP}:5003..."
gst-launch-1.0 -e -v \
  alsasrc device=default ! \
  audio/x-raw,format=S16LE,channels=1,rate=44100 ! \
  audioconvert ! \
  audioresample ! \
  rtpL16pay pt=97 ! \
  udpsink host=$PEER_IP port=5003 sync=false &
AUDIO_SEND_PID=$!

# 3. 接收对方视频（保持原逻辑，确保管道连贯）
echo "[视频] 接收来自 ${PEER_IP} 的视频..."
gst-launch-1.0 -e -v \
  udpsrc port=5000 buffer-size=524288 ! \
  application/x-rtp,media=video,clock-rate=90000,encoding-name=H264,payload=96 ! \
  rtph264depay ! \
  h264parse ! \
  avdec_h264 ! \
  videoconvert ! \
  autovideosink sync=false &
VIDEO_RECV_PID=$!

# 4. 接收对方音频（修复语法错误：元素用!连接，明确格式匹配）
echo "[音频] 接收来自 ${PEER_IP} 的音频（输出到 ${AUDIO_OUTPUT}）..."
gst-launch-1.0 -e -v \
  udpsrc port=5002 buffer-size=524288 ! \
  application/x-rtp,media=audio,clock-rate=44100,encoding-name=L16,payload=97 ! \
  rtpL16depay ! \
  audioconvert ! \
  audioresample ! \
  alsasink device=$AUDIO_OUTPUT sync=false &
AUDIO_RECV_PID=$!

# 捕获Ctrl+C，终止所有进程
trap "echo '停止传输...'; \
      kill $VIDEO_SEND_PID $AUDIO_SEND_PID $VIDEO_RECV_PID $AUDIO_RECV_PID 2>/dev/null; \
      exit 0" SIGINT    

# 保持脚本运行直到子进程结束
wait
<script setup lang="ts">
import { useVideoChatStore } from '@/store'
import { VideoCameraOutlined } from '@ant-design/icons-vue'

const videoChatState = useVideoChatStore()
const accessClick = async () => {
  videoChatState.accessDevice()
}
</script>

<template>
  <div class="access-wrap">
    <button class="access-panel" type="button" @click="accessClick">
      <span class="icon-wrap">
        <VideoCameraOutlined />
      </span>
      <strong>唤醒数字人</strong>
      <p>先获取摄像头和麦克风权限，再进入当前数字人的实时对话。</p>
    </button>
  </div>
</template>

<style lang="less" scoped>
.access-wrap {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
  background: linear-gradient(180deg, rgba(17, 24, 39, 0.2), rgba(17, 24, 39, 0.36));
  backdrop-filter: blur(8px);
}

.access-panel {
  width: min(360px, 100%);
  padding: 28px 24px;
  border: 1px solid rgba(255, 255, 255, 0.12);
  border-radius: 28px;
  background: rgba(255, 255, 255, 0.12);
  color: #f7fbff;
  box-shadow: 0 18px 36px rgba(0, 0, 0, 0.18);
  backdrop-filter: blur(18px);
}

.access-panel strong {
  display: block;
  margin-top: 16px;
  font-size: 22px;
}

.access-panel p {
  margin: 10px 0 0;
  color: rgba(247, 251, 255, 0.82);
}

.icon-wrap {
  display: inline-grid;
  place-items: center;
  width: 56px;
  height: 56px;
  border-radius: 18px;
  font-size: 28px;
  background: linear-gradient(145deg, rgba(109, 167, 199, 0.92), rgba(143, 210, 194, 0.92));
}
</style>

<template>
  <div class="page-container" ref="wrapRef">
    <div class="content-container">
      <div
        class="video-container"
        :style="{
          visibility: webcamAccessed ? 'visible' : 'hidden',
          aspectRatio: remoteAspectRatio,
        }"
      >
        <div
          :class="`local-video-container ${streamState === 'open' ? 'scaled' : ''}`"
          v-show="hasCamera && !cameraOff"
          ref="localVideoContainerRef"
        >
          <video
            class="local-video"
            ref="localVideoRef"
            autoplay
            muted
            playsinline
            :style="{
              visibility: cameraOff ? 'hidden' : 'visible',
              display: !hasCamera || cameraOff ? 'none' : 'block',
            }"
          />
        </div>
        <div class="remote-video-container" ref="remoteVideoContainerRef">
          <video
            v-if="!avatarType"
            class="remote-video"
            v-show="streamState === 'open'"
            @playing="onplayingRemoteVideo"
            ref="remoteVideoRef"
            autoplay
            playsinline
            :muted="volumeMuted"
          />
          <div
            v-if="streamState === 'open' && showChatRecords"
            class="chat-records-container inline"
            :class="{ 'chat-records-container--wide': !hasCamera || cameraOff }"
          >
            <ChatRecords
              ref="chatRecordsInstanceRef"
              :chatRecords="chatRecords.filter((_, index) => index >= chatRecords.length - 4)"
            />
          </div>
        </div>

        <div class="actions">
          <ActionGroup />
        </div>
      </div>
      <div v-if="webcamAccessed" class="bottom-controls">
        <template v-if="(!hasMic || micMuted) && streamState === 'open'">
          <ChatInput
            :replying="replying"
            @interrupt="onInterrupt"
            @send="onSend"
            @stop="videoChatState.startWebRTC"
          />
        </template>
        <template v-else>
          <ChatBtn
            @start-chat="onStartChat"
            :audio-source-callback="audioSourceCallback"
            :streamState="streamState"
            wave-color="#6da7c7"
          />
        </template>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import ActionGroup from '@/components/ActionGroup.vue';
import ChatBtn from '@/components/ChatBtn.vue';
import ChatInput from '@/components/ChatInput.vue';
import ChatRecords from '@/components/ChatRecords.vue';
import { useVideoChatStore } from '@/store';
import { useVisionStore } from '@/store/vision';
import { storeToRefs } from 'pinia';
import { onMounted, ref, useTemplateRef, watch } from 'vue';
const visionState = useVisionStore();
const videoChatState = useVideoChatStore();
const wrapRef = ref<HTMLDivElement>();

const localVideoContainerRef = ref<HTMLDivElement>();
const remoteVideoContainerRef = ref<HTMLDivElement>();
const localVideoRef = ref<HTMLVideoElement>();
const remoteVideoRef = ref<HTMLVideoElement>();
const remoteAspectRatio = ref('9 / 16');
const boundChatChannel = ref<RTCDataChannel | null>(null);
const onplayingRemoteVideo = () => {
  if (remoteVideoRef.value) {
    remoteAspectRatio.value = `${remoteVideoRef.value.videoWidth} / ${remoteVideoRef.value.videoHeight}`;
  }
};

const audioSourceCallback = () => {
  return videoChatState.localStream;
};

onMounted(() => {
  const wrapperRef = wrapRef.value;
  visionState.wrapperRef = wrapperRef;
  wrapperRef!.getBoundingClientRect();
  wrapperRect.value.width = wrapperRef!.clientWidth;
  wrapperRect.value.height = wrapperRef!.clientHeight;
  visionState.isLandscape = wrapperRect.value.width > wrapperRect.value.height;
  console.log(wrapperRect);

  visionState.remoteVideoContainerRef = remoteVideoContainerRef.value;
  visionState.localVideoContainerRef = localVideoContainerRef.value;
  visionState.localVideoRef = localVideoRef.value;
  visionState.remoteVideoRef = remoteVideoRef.value;
  visionState.wrapperRef = wrapRef.value;
});
const {
  hasCamera,
  hasMic,
  micMuted,
  cameraOff,
  webcamAccessed,
  streamState,
  avatarType,
  volumeMuted,
  replying,
  showChatRecords,
  chatRecords,
} = storeToRefs(videoChatState);
const { wrapperRect } = storeToRefs(visionState);

function onStartChat() {
  videoChatState.startWebRTC();
}

function initChatDataChannel() {
  if (!videoChatState.chatDataChannel || boundChatChannel.value === videoChatState.chatDataChannel) return;
  const channel = videoChatState.chatDataChannel;
  boundChatChannel.value = channel;
  channel.addEventListener('close', () => {
    if (boundChatChannel.value === channel) {
      boundChatChannel.value = null;
    }
  });
  channel.addEventListener('message', (event) => {
    const data = JSON.parse(event.data);
    if (data.type === 'chat') {
      const index = videoChatState.chatRecords.findIndex((item) => {
        return item.id === data.id;
      });
      if (index !== -1) {
        const item = videoChatState.chatRecords[index];
        item.message += data.message;
        videoChatState.chatRecords.splice(index, 1, item);
        videoChatState.chatRecords = [...videoChatState.chatRecords];
      } else {
        videoChatState.chatRecords = [
          ...videoChatState.chatRecords,
          {
            id: data.id,
            role: data.role || 'human', // TODO: 默认值测试后续删除
            message: data.message,
          },
        ];
      }
    } else if (data.type === 'avatar_end') {
      videoChatState.replying = false;
      videoChatState.handleRtcStatus({ phase: 'avatar_text_end', latency_ms: data.latency_ms });
    } else if (data.type === 'status') {
      videoChatState.handleRtcStatus(data);
    }
  });
}

watch(
  () => videoChatState.chatDataChannel,
  () => {
    initChatDataChannel();
  },
  { immediate: true },
);

function onInterrupt() {
  if (videoChatState.chatDataChannel) {
    videoChatState.chatDataChannel.send(JSON.stringify({ type: 'stop_chat' }));
  }
}

const chatRecordsInstanceRef = useTemplateRef<any>('chatRecordsInstanceRef');
function onSend(message: string) {
  if (!message) return;
  if (!videoChatState.chatDataChannel) return;
  videoChatState.chatDataChannel.send(JSON.stringify({ type: 'chat', data: message }));
  videoChatState.replying = true;
  chatRecordsInstanceRef.value?.scrollToBottom();
}
</script>
<style lang="less" scoped>
@import './index.less';
</style>

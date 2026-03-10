<template>
  <div id="app">
    <el-container style="height: 100vh">
      <!-- 顶部导航栏 -->
      <el-header style="background-color: #409EFF; color: white; display: flex; align-items: center; justify-content: space-between;">
        <div style="display: flex; align-items: center;">
          <h2 style="margin: 0;">🎵 Android Audio Log 智能分析系统</h2>
        </div>
        <el-menu
          :default-active="activeIndex"
          mode="horizontal"
          background-color="#409EFF"
          text-color="#fff"
          active-text-color="#ffd04b"
          router
          @select="handleSelect"
        >
          <el-menu-item index="/create">创建任务</el-menu-item>
          <el-menu-item index="/">任务列表</el-menu-item>
        </el-menu>
      </el-header>

      <!-- 主内容区 -->
      <el-main style="background-color: #f5f5f5; padding: 20px;">
        <router-view />
      </el-main>
    </el-container>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()

const activeIndex = computed(() => route.path)

const handleSelect = (key, keyPath) => {
  console.log(key, keyPath)
}
</script>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

#app {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
}

.el-main {
  padding: 20px;
}
</style>

<template>
  <el-container class="user-layout">
    <!-- 顶部导航 -->
    <el-header class="user-header">
      <div class="header-left">
        <el-icon :size="24" color="#409eff"><Monitor /></el-icon>
        <span class="app-title">企业知识库</span>
      </div>

      <el-menu
        :default-active="activeMenu"
        mode="horizontal"
        :ellipsis="false"
        router
        class="header-menu"
      >
        <el-menu-item index="/user/knowledge">
          <el-icon><Collection /></el-icon>
          知识库
        </el-menu-item>
        <el-menu-item index="/user/qa">
          <el-icon><ChatDotSquare /></el-icon>
          智能问答
        </el-menu-item>
      </el-menu>

      <div class="header-right">
        <el-dropdown trigger="click">
          <span class="user-info">
            <el-avatar :size="32" icon="User" style="background:#409eff" />
            <span class="username">{{ userInfo?.nickname || userInfo?.username }}</span>
          </span>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item v-if="userInfo?.role === 'admin'" @click="goToAdmin">
                <el-icon><Setting /></el-icon> 后台管理
              </el-dropdown-item>
              <el-dropdown-item divided @click="handleLogout">
                <el-icon><SwitchButton /></el-icon> 退出登录
              </el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </div>
    </el-header>

    <!-- 主体区域 -->
    <el-main class="user-main">
      <router-view />
    </el-main>
  </el-container>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessageBox } from 'element-plus'
import {
  Monitor, Collection, ChatDotSquare, Setting, SwitchButton
} from '@element-plus/icons-vue'

const route = useRoute()
const router = useRouter()
const userInfo = ref({})

onMounted(() => {
  const info = localStorage.getItem('userInfo')
  if (info) userInfo.value = JSON.parse(info)
})

const activeMenu = computed(() => route.path)

const handleLogout = async () => {
  try {
    await ElMessageBox.confirm('确认退出登录？', '提示', { confirmButtonText: '确认', cancelButtonText: '取消' })
    localStorage.clear()
    router.push('/login')
  } catch {}
}

const goToAdmin = () => {
  router.push('/admin/dashboard')
}
</script>

<style scoped>
.user-layout {
  min-height: 100vh;
  background: #f0f2f5;
}

.user-header {
  background: #fff;
  border-bottom: 1px solid #e4e7ed;
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 60px;
  padding: 0 24px;
  box-shadow: 0 1px 4px rgba(0,0,0,0.04);
}

.header-left {
  display: flex;
  align-items: center;
  gap: 10px;
}

.app-title {
  font-size: 18px;
  font-weight: 600;
  color: #1a2a3a;
}

.header-menu {
  flex: 1;
  justify-content: center;
  border-bottom: none;
}

.header-right {
  display: flex;
  align-items: center;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
}

.username {
  font-size: 14px;
  color: #303133;
}

.user-main {
  padding: 24px;
  max-width: 1200px;
  margin: 0 auto;
  width: 100%;
}
</style>

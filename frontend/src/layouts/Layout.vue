<template>
  <el-container class="common-layout">
    <el-header class="app-header" height="56px">
      <el-button
        v-if="isMobile"
        class="menu-toggle"
        :icon="IconMenu"
        text
        @click="drawerVisible = true"
      />
      <div class="header-left">
        <img class="logo" src="@/assets/imgs/logo.jpg" alt="校园生活服务" />
        <div class="title">校园生活服务</div>
      </div>
      <div class="header-right">
        <el-dropdown @command="handleCommand">
          <div class="user-trigger">
            <img class="avatar" :src="userInfo.avatar" alt="用户头像" />
            <div class="username">{{ userInfo.name }}</div>
          </div>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="profile">个人信息</el-dropdown-item>
              <el-dropdown-item command="password">修改密码</el-dropdown-item>
              <el-dropdown-item command="logout" divided>退出登录</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </div>
    </el-header>

    <el-container class="body-container">
      <!-- 桌面端：固定侧栏 -->
      <el-aside v-if="!isMobile" width="220px" class="aside">
        <SideMenu />
      </el-aside>
      <!-- 内容区：移动端占满全宽 -->
      <el-main class="main">
        <router-view />
      </el-main>
    </el-container>

    <!-- 移动端：抽屉式菜单 -->
    <el-drawer
      v-model="drawerVisible"
      class="mobile-drawer"
      title="校园生活服务"
      direction="ltr"
      size="220px"
    >
      <SideMenu @select="drawerVisible = false" />
    </el-drawer>

  </el-container>
</template>

<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { Menu as IconMenu } from '@element-plus/icons-vue'
import SideMenu from './SideMenu.vue'
import { logout } from '@/utils/.auth'
import { useUser } from '@/utils/user'

const { userInfo } = useUser()
const router = useRouter()

// 移动端断点：小于该宽度时侧栏收起为抽屉，内容区占满全宽
const MOBILE_BREAKPOINT = 768
const isMobile = ref(false)
const drawerVisible = ref(false)

function checkMobile() {
  const mobile = window.innerWidth < MOBILE_BREAKPOINT
  isMobile.value = mobile
  // 切回桌面端时收起抽屉，避免残留
  if (!mobile) drawerVisible.value = false
}

onMounted(() => {
  checkMobile()
  window.addEventListener('resize', checkMobile)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', checkMobile)
})

const handleCommand = (command) => {
  if (command === 'profile') {
    router.push('/manager/profile')
  } else if (command === 'password') {
    router.push('/manager/password')
  } else if (command === 'logout') {
    logout()
    router.push('/login')
  }
}
</script>

<style scoped>
.common-layout {
  min-height: 100vh;
}

.app-header {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 0 12px;
  border-bottom: 1px solid #ddd;
  background-color: #fff;
}

.menu-toggle {
  flex-shrink: 0;
  font-size: 22px;
}

.header-left {
  flex: 1;
  display: flex;
  align-items: center;
  min-width: 0;
}

.logo {
  height: 36px;
  margin-right: 10px;
}

.title {
  font-size: 22px;
  font-weight: bold;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.user-trigger {
  display: flex;
  align-items: center;
  font-size: 12px;
  cursor: pointer;
}

.avatar {
  height: 30px;
  border-radius: 50%;
}

.username {
  margin-left: 3px;
}

/* 抽屉内菜单占满剩余高度 */
.mobile-drawer :deep(.el-drawer__body) {
  padding: 0;
  display: flex;
  flex-direction: column;
}

.mobile-drawer :deep(.side-menu) {
  height: auto;
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  border-right: none;
}

/* ===== 移动端适配 ===== */
@media (max-width: 768px) {
  .app-header {
    gap: 6px;
    padding: 0 8px;
  }
  .logo {
    height: 28px;
    margin-right: 6px;
  }
  .title {
    font-size: 16px;
  }
  .username {
    display: none;
  }
  .main.el-main {
    padding: 10px;
  }
}
</style>

<template>
  <el-menu
    class="side-menu"
    :default-active="route.path"
    router
    @select="onSelect"
  >
    <el-menu-item index="/manager/home">
      <el-icon><IconMenu /></el-icon>
      <span>系统首页</span>
    </el-menu-item>
    <el-menu-item v-if="userInfo.role !== 'admin'" index="/manager/lablist">
      <el-icon><OfficeBuilding /></el-icon>
      <span>健身房列表</span>
    </el-menu-item>
    <el-menu-item v-if="userInfo.role === 'admin'" index="/manager/lab">
      <el-icon><House /></el-icon>
      <span>健身房管理</span>
    </el-menu-item>
    <el-menu-item v-if="userInfo.role === 'admin'" index="/manager/equ">
      <el-icon><Setting /></el-icon>
      <span>器材管理</span>
    </el-menu-item>
    <el-menu-item v-if="userInfo.role === 'admin'" index="/manager/user">
      <el-icon><User /></el-icon>
      <span>用户管理</span>
    </el-menu-item>
    <el-menu-item v-if="userInfo.role === 'admin'" index="/manager/course">
      <el-icon><Reading /></el-icon>
      <span>课程管理</span>
    </el-menu-item>
    <el-menu-item v-if="userInfo.role === 'admin'" index="/manager/cuisine">
      <el-icon><Dish /></el-icon>
      <span>菜品管理</span>
    </el-menu-item>
    <el-menu-item v-if="userInfo.role === 'admin'" index="/manager/schedule">
      <el-icon><Calendar /></el-icon>
      <span>课表管理</span>
    </el-menu-item>
    <el-menu-item v-if="userInfo.role !== 'admin'" index="/manager/my-schedule">
      <el-icon><Calendar /></el-icon>
      <span>我的课表</span>
    </el-menu-item>
    <el-menu-item index="/manager/study-plan">
      <el-icon><Notebook /></el-icon>
      <span>我的目标</span>
    </el-menu-item>
    <el-menu-item index="/manager/chat">
      <el-icon><ChatDotRound /></el-icon>
      <span>AI 助手</span>
    </el-menu-item>
  </el-menu>
</template>

<script setup>
import { useRoute } from 'vue-router'
import {
  Menu as IconMenu,
  House,
  Setting,
  User,
  OfficeBuilding,
  Reading,
  Dish,
  Calendar,
  Notebook,
  ChatDotRound
} from '@element-plus/icons-vue'
import { useUser } from '@/utils/user'

const emit = defineEmits(['select'])
const { userInfo } = useUser()
const route = useRoute()

function onSelect() {
  emit('select')
}
</script>

<style scoped>
.side-menu {
  height: 100%;
  border-right: 1px solid #ddd;
}
</style>

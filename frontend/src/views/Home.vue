<template>
  <div class="dashboard">
    <!-- 欢迎横幅 -->
    <div class="welcome-banner">
      <div class="welcome-left">
        <div class="welcome-greeting">
          {{ greeting }}，{{ userInfo?.name || '同学' }}
          <el-tag v-if="userInfo?.role === 'admin'" size="small" class="role-tag" type="warning">管理员</el-tag>
          <el-tag v-else size="small" class="role-tag" type="success">学生</el-tag>
        </div>
        <div class="welcome-sub">{{ todayText }} · 欢迎使用校园 AI 助手</div>
      </div>
      <div class="welcome-right">
        <el-button type="primary" :icon="ChatDotRound" @click="go('/manager/chat')">去和 AI 对话</el-button>
      </div>
    </div>

    <!-- 统计卡片 -->
    <div class="stat-row">
      <el-card class="stat-card" shadow="hover">
        <div class="stat-icon" style="background:#fdf1e3;color:#d98e2b"><Dish /></div>
        <div class="stat-info">
          <div class="stat-value">{{ stats.cuisine }}</div>
          <div class="stat-label">食堂菜品</div>
        </div>
      </el-card>
      <el-card class="stat-card" shadow="hover">
        <div class="stat-icon" style="background:#e8f3ec;color:#4c9a68"><OfficeBuilding /></div>
        <div class="stat-info">
          <div class="stat-value">{{ stats.gym }}</div>
          <div class="stat-label">健身房</div>
        </div>
      </el-card>
      <el-card class="stat-card" shadow="hover">
        <div class="stat-icon" style="background:#e6f0fb;color:#4a7db5"><Calendar /></div>
        <div class="stat-info">
          <div class="stat-value">{{ stats.todayCourses }}</div>
          <div class="stat-label">今日课程</div>
        </div>
      </el-card>
    </div>

    <!-- 快捷入口 -->
    <div class="section-title">快捷入口</div>
    <div class="quick-row">
      <div
        v-for="q in quickLinks"
        :key="q.path"
        class="quick-card"
        @click="go(q.path)"
      >
        <div class="quick-icon" :style="{ background: q.bg, color: q.color }">
          <component :is="q.icon" />
        </div>
        <div class="quick-text">
          <div class="quick-title">{{ q.title }}</div>
          <div class="quick-desc">{{ q.desc }}</div>
        </div>
      </div>
    </div>

    <!-- 今日课表 -->
    <div class="section-title">今日课表</div>
    <el-card class="schedule-card" shadow="never" v-loading="loading">
      <template v-if="todayCourses.length">
        <div
          v-for="c in todayCourses"
          :key="c.id"
          class="course-item"
        >
          <div class="course-time">
            <div>{{ c.start_time || '—' }}</div>
            <div class="time-divider"></div>
            <div>{{ c.end_time || '—' }}</div>
          </div>
          <div class="course-main">
            <div class="course-name">{{ c.course_name }}</div>
            <div class="course-meta">
              <span class="course-period">{{ c.period }}</span>
              <span v-if="c.location" class="course-location">{{ c.location }}</span>
            </div>
          </div>
        </div>
      </template>
      <el-empty v-else description="今天没有课，好好休息吧~" :image-size="80" />
    </el-card>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import {
  ChatDotRound,
  Dish,
  OfficeBuilding,
  Calendar,
  Notebook,
  User
} from '@element-plus/icons-vue'
import { useUser } from '@/utils/user'
import { getCuisinePageList } from '@/api/cuisine'
import { getLabPageList } from '@/api/lab'
import { getSchedulePageList } from '@/api/schedule'

const router = useRouter()
const { userInfo } = useUser()

const loading = ref(false)
const todayCourses = ref([])
const stats = reactive({ cuisine: 0, gym: 0, todayCourses: 0 })

// 快捷入口
const quickLinks = [
  { title: 'AI 助手', desc: '智能对话 · 图片识别', path: '/manager/chat', icon: ChatDotRound, bg: '#fdf1e3', color: '#d98e2b' },
  { title: '我的课表', desc: '查看与管理课程', path: '/manager/my-schedule', icon: Calendar, bg: '#e6f0fb', color: '#4a7db5' },
  { title: '学习计划', desc: '制定学习目标', path: '/manager/study-plan', icon: Notebook, bg: '#e8f3ec', color: '#4c9a68' },
  { title: '健身房', desc: '健身房与器材', path: '/manager/lablist', icon: OfficeBuilding, bg: '#f3eefb', color: '#8b6cc0' }
]

// 问候语
const greeting = computed(() => {
  const h = new Date().getHours()
  if (h < 6) return '夜深了'
  if (h < 12) return '早上好'
  if (h < 14) return '中午好'
  if (h < 18) return '下午好'
  return '晚上好'
})

const todayText = computed(() => {
  const weekdays = ['日', '一', '二', '三', '四', '五', '六']
  const now = new Date()
  const y = now.getFullYear()
  const m = now.getMonth() + 1
  const d = now.getDate()
  const w = weekdays[now.getDay()]
  return `${y}年${m}月${d}日 星期${w}`
})

function go(path) {
  router.push(path)
}

// 计算今天是星期几（1=周一 ~ 7=周日）
function todayWeekday() {
  const d = new Date().getDay() // 0=周日
  return d === 0 ? 7 : d
}

async function loadStats() {
  loading.value = true
  try {
    // 并行拉取菜品数、健身房数、今日课表
    const [cuisineRes, gymRes, scheduleRes] = await Promise.all([
      getCuisinePageList({ page: 1, page_size: 1 }).catch(() => null),
      getLabPageList({ page: 1, page_size: 1 }).catch(() => null),
      getSchedulePageList({ page: 1, page_size: 50, weekday: todayWeekday() }).catch(() => null)
    ])

    stats.cuisine = cuisineRes?.data?.total ?? 0
    stats.gym = gymRes?.data?.total ?? 0

    const items = scheduleRes?.data?.items ?? []
    todayCourses.value = items
    stats.todayCourses = items.length
  } catch (e) {
    // 统计失败不阻断首页展示
  } finally {
    loading.value = false
  }
}

onMounted(loadStats)
</script>

<style scoped>
.dashboard {
  padding: 4px;
}

/* 欢迎横幅 */
.welcome-banner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 24px 28px;
  border-radius: 12px;
  background: linear-gradient(135deg, #a8c8e8 0%, #cfe0f0 100%);
  color: #2c4a66;
  margin-bottom: 20px;
}
.welcome-greeting {
  font-size: 24px;
  font-weight: 700;
  display: flex;
  align-items: center;
  gap: 10px;
}
.role-tag {
  vertical-align: middle;
}
.welcome-sub {
  margin-top: 8px;
  font-size: 14px;
  color: #4a6a88;
}
.welcome-right :deep(.el-button) {
  white-space: nowrap;
}

/* 统计卡片 */
.stat-row {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 16px;
  margin-bottom: 20px;
}
.stat-card :deep(.el-card__body) {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 18px 20px;
}
.stat-icon {
  width: 48px;
  height: 48px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 24px;
}
.stat-value {
  font-size: 26px;
  font-weight: 700;
  color: #3e3226;
  line-height: 1.1;
}
.stat-label {
  font-size: 13px;
  color: #8a7f6a;
  margin-top: 2px;
}

/* 快捷入口 */
.section-title {
  font-size: 16px;
  font-weight: 700;
  color: #3e3226;
  margin: 8px 0 14px;
  padding-left: 10px;
  border-left: 4px solid #d98e2b;
}
.quick-row {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
  margin-bottom: 24px;
}
.quick-card {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 18px 16px;
  border-radius: 10px;
  border: 1px solid #e8e2d5;
  background: #fff;
  cursor: pointer;
  transition: all 0.2s;
}
.quick-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 6px 16px rgba(62, 50, 38, 0.1);
  border-color: #d98e2b;
}
.quick-icon {
  width: 44px;
  height: 44px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 22px;
  flex-shrink: 0;
}
.quick-title {
  font-size: 15px;
  font-weight: 600;
  color: #3e3226;
}
.quick-desc {
  font-size: 12px;
  color: #a49a8a;
  margin-top: 2px;
}

/* 今日课表 */
.schedule-card {
  border-radius: 10px;
}
.course-item {
  display: flex;
  gap: 16px;
  padding: 14px 8px;
  border-bottom: 1px dashed #f0ece2;
}
.course-item:last-child {
  border-bottom: none;
}
.course-time {
  width: 64px;
  flex-shrink: 0;
  text-align: center;
  font-size: 13px;
  color: #5a4a36;
  font-weight: 600;
}
.time-divider {
  height: 1px;
  background: #e0d9c8;
  margin: 4px 0;
}
.course-main {
  flex: 1;
}
.course-name {
  font-size: 15px;
  font-weight: 600;
  color: #3e3226;
}
.course-meta {
  margin-top: 4px;
  font-size: 12px;
  color: #8a7f6a;
  display: flex;
  gap: 12px;
}
.course-period {
  background: #f8f0dc;
  color: #b0562b;
  padding: 1px 8px;
  border-radius: 10px;
}

/* 响应式 */
@media (max-width: 768px) {
  .welcome-banner {
    flex-direction: column;
    align-items: flex-start;
    padding: 18px 20px;
  }
  .welcome-greeting {
    font-size: 20px;
  }
  .stat-row {
    grid-template-columns: 1fr;
  }
  .quick-row {
    grid-template-columns: 1fr 1fr;
  }
}
</style>

<template>
  <el-card style="max-width: 960px">
    <template #header>
      <div style="display: flex; justify-content: space-between; align-items: center">
        <div style="font-size: 16px; font-weight: bold">
          <span>我的课表</span>
        </div>
        <el-select
          v-model="filterWeekday"
          placeholder="选择星期"
          clearable
          style="width: 160px"
          @change="handleWeekdayChange"
        >
          <el-option v-for="(t, i) in weekdays" :key="i + 1" :label="t" :value="i + 1" />
        </el-select>
      </div>
    </template>

    <div v-loading="loading">
      <el-table :data="tableData" style="width: 100%">
        <el-table-column prop="weekday_text" label="星期" width="100" />
        <el-table-column prop="period" label="节次" width="100" />
        <el-table-column prop="start_time" label="开始时间" width="100" />
        <el-table-column prop="end_time" label="结束时间" width="100" />
        <el-table-column prop="course_name" label="课程" width="140" />
        <el-table-column prop="location" label="地点" />
      </el-table>

      <el-empty v-if="!loading && tableData.length === 0" description="暂无课表安排" />
    </div>
  </el-card>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { getSchedulePageList } from '@/api/schedule'

const loading = ref(false)
const tableData = ref([])
const filterWeekday = ref('')
const weekdays = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']

const load = async () => {
  loading.value = true
  try {
    const params = { page: 1, page_size: 100 }
    if (filterWeekday.value) params.weekday = filterWeekday.value
    const res = await getSchedulePageList(params)
    if (res.code === 200) {
      tableData.value = res.data?.items || []
    } else {
      ElMessage.error(res.message || '加载失败')
    }
  } catch (e) {
    ElMessage.error('网络异常，请稍后重试')
  } finally {
    loading.value = false
  }
}

const handleWeekdayChange = () => {
  load()
}

onMounted(() => load())
</script>

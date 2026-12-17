<template>
  <el-card style="max-width: 960px">
    <template #header>
      <div style="font-size: 16px; font-weight: bold">
        <span>课表管理</span>
      </div>
    </template>

    <div style="margin-bottom: 10px; display: flex; gap: 10px; flex-wrap: wrap">
      <el-select
        v-model="params.user_id"
        placeholder="选择学生"
        clearable
        style="width: 160px"
        @change="handleSearch"
      >
        <el-option
          v-for="u in studentOptions"
          :key="u.id"
          :label="`${u.name} (${u.username})`"
          :value="u.id"
        />
      </el-select>
      <el-select
        v-model="params.weekday"
        placeholder="选择星期"
        clearable
        style="width: 160px"
        @change="handleSearch"
      >
        <el-option v-for="(t, i) in weekdays" :key="i + 1" :label="t" :value="i + 1" />
      </el-select>
      <el-button type="primary" :icon="Search" @click="handleSearch">查询</el-button>
      <el-button @click="handleReset">重置</el-button>
      <el-button type="success" :icon="Plus" @click="handleCreate">新增课表</el-button>
    </div>

    <el-table :data="tableData" v-loading="loading" style="width: 100%" max-height="500">
      <el-table-column prop="username" label="账号" width="120" />
      <el-table-column prop="real_name" label="姓名" width="100" />
      <el-table-column prop="weekday_text" label="星期" width="100" />
      <el-table-column prop="period" label="节次" width="100" />
      <el-table-column prop="start_time" label="开始时间" width="100" />
      <el-table-column prop="end_time" label="结束时间" width="100" />
      <el-table-column prop="course_name" label="课程" width="140" />
      <el-table-column prop="location" label="地点" show-overflow-tooltip />
      <el-table-column label="操作" width="150" fixed="right">
        <template #default="{ row }">
          <el-button link type="primary" @click="handleEdit(row)">编辑</el-button>
          <el-button link type="danger" @click="handleDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <div style="margin-top: 10px; text-align: right">
      <el-pagination
        background
        layout="total, prev, pager, next"
        :total="total"
        :current-page="params.page"
        :page-size="params.pageSize"
        @current-change="handlePageChange"
      />
    </div>
  </el-card>

  <el-dialog v-model="dialogVisible" :title="form.id ? '编辑课表' : '新增课表'" width="480">
    <el-form ref="formRef" :model="form" :rules="rules" label-width="80px">
      <el-form-item label="学生" prop="user_id">
        <el-select
          v-model="form.user_id"
          placeholder="请选择学生"
          :disabled="!!form.id"
          style="width: 100%"
        >
          <el-option
            v-for="u in studentOptions"
            :key="u.id"
            :label="`${u.name} (${u.username})`"
            :value="u.id"
          />
        </el-select>
      </el-form-item>
      <el-form-item label="星期" prop="weekday">
        <el-select v-model="form.weekday" placeholder="请选择星期" style="width: 100%">
          <el-option v-for="(t, i) in weekdays" :key="i + 1" :label="t" :value="i + 1" />
        </el-select>
      </el-form-item>
      <el-form-item label="节次" prop="period">
        <el-select v-model="form.period" placeholder="请选择节次" style="width: 100%">
          <el-option label="第1-2节" value="第1-2节" />
          <el-option label="第3-4节" value="第3-4节" />
          <el-option label="第5-6节" value="第5-6节" />
          <el-option label="第7-8节" value="第7-8节" />
          <el-option label="第9-10节" value="第9-10节" />
        </el-select>
      </el-form-item>
      <el-form-item label="开始时间" prop="start_time">
        <el-time-picker
          v-model="form.start_time"
          placeholder="选择开始时间"
          value-format="HH:mm"
          format="HH:mm"
          style="width: 100%"
        />
      </el-form-item>
      <el-form-item label="课程" prop="course_id">
        <el-select v-model="form.course_id" placeholder="请选择课程" style="width: 100%">
          <el-option v-for="c in courseOptions" :key="c.id" :label="c.name" :value="c.id" />
        </el-select>
      </el-form-item>
      <el-form-item label="地点" prop="location">
        <el-input v-model="form.location" placeholder="请输入上课地点" clearable />
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button type="primary" :loading="submitting" @click="handleSubmit">保存</el-button>
      <el-button @click="dialogVisible = false">取消</el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Plus } from '@element-plus/icons-vue'
import { createSchedule, deleteSchedule, getSchedulePageList, updateSchedule } from '@/api/schedule'
import { getCoursePageList } from '@/api/course'
import { getUserPageList } from '@/api/user'

const params = reactive({
  page: 1,
  pageSize: 10,
  user_id: null,
  weekday: null
})

const weekdays = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']

const loading = ref(false)
const submitting = ref(false)
const tableData = ref([])
const total = ref(0)
const dialogVisible = ref(false)
const formRef = ref(null)
const studentOptions = ref([])
const courseOptions = ref([])

const form = reactive({
  id: null,
  user_id: null,
  weekday: null,
  period: '',
  start_time: '',
  course_id: null,
  location: ''
})

const rules = {
  user_id: [{ required: true, message: '请选择学生', trigger: 'change' }],
  weekday: [{ required: true, message: '请选择星期', trigger: 'change' }],
  period: [{ required: true, message: '请选择节次', trigger: 'change' }],
  course_id: [{ required: true, message: '请选择课程', trigger: 'change' }],
  location: [{ required: true, message: '请输入地点', trigger: 'blur' }]
}

function resetForm() {
  Object.assign(form, {
    id: null,
    user_id: null,
    weekday: null,
    period: '',
    start_time: '',
    course_id: null,
    location: ''
  })
}

async function loadOptions() {
  try {
    const [users, courses] = await Promise.all([
      getUserPageList({ page: 1, page_size: 100 }),
      getCoursePageList({ page: 1, page_size: 100 })
    ])
    studentOptions.value = (users.data?.items || []).filter((u) => u.role !== 'admin')
    courseOptions.value = courses.data?.items || []
  } catch (e) {
    // 静默失败
  }
}

function handleCreate() {
  resetForm()
  formRef.value?.clearValidate()
  dialogVisible.value = true
}

function handleEdit(row) {
  resetForm()
  Object.assign(form, {
    id: row.id,
    user_id: row.user_id,
    weekday: row.weekday,
    period: row.period,
    start_time: row.start_time || '',
    course_id: row.course_id,
    location: row.location
  })
  formRef.value?.clearValidate()
  dialogVisible.value = true
}

async function handleSubmit() {
  if (!formRef.value) return
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return

  submitting.value = true
  try {
    const data = {
      user_id: form.user_id,
      weekday: form.weekday,
      period: form.period,
      start_time: form.start_time || null,
      course_id: form.course_id,
      location: form.location
    }
    const res = form.id ? await updateSchedule(form.id, data) : await createSchedule(data)
    if (res.code === 200) {
      ElMessage.success(form.id ? '保存成功' : '新增成功')
      dialogVisible.value = false
      load()
    } else {
      ElMessage.error(res.message || '操作失败')
    }
  } catch (e) {
    ElMessage.error('网络异常，请稍后重试')
  } finally {
    submitting.value = false
  }
}

async function handleDelete(row) {
  try {
    await ElMessageBox.confirm(
      `确认删除课表（${row.real_name} ${row.weekday_text} ${row.period}）？`,
      '提示',
      {
        type: 'warning'
      }
    )
  } catch {
    return
  }
  try {
    const res = await deleteSchedule(row.id)
    if (res.code === 200) {
      ElMessage.success('删除成功')
      if (tableData.value.length === 1 && params.page > 1) {
        params.page -= 1
      }
      load()
    } else {
      ElMessage.error(res.message || '删除失败')
    }
  } catch (e) {
    ElMessage.error('网络异常，请稍后重试')
  }
}

const load = async () => {
  loading.value = true
  try {
    const res = await getSchedulePageList({
      page: params.page,
      page_size: params.pageSize,
      user_id: params.user_id || undefined,
      weekday: params.weekday || undefined
    })
    console.log('课表响应:', res) // 调试用
    if (res.code === 200) {
      tableData.value = res.data?.items || []
      total.value = res.data?.total || 0
    } else {
      ElMessage.error(res.message || '加载失败')
    }
  } catch (e) {
    ElMessage.error('网络异常，请稍后重试')
  } finally {
    loading.value = false
  }
}

const handleSearch = () => {
  params.page = 1
  load()
}

const handleReset = () => {
  params.user_id = null
  params.weekday = null
  params.page = 1
  load()
}

const handlePageChange = (page) => {
  params.page = page
  load()
}

onMounted(() => {
  loadOptions()
  load()
})
</script>

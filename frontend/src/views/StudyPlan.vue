<template>
  <el-card style="max-width: 900px">
    <template #header>
      <div style="display: flex; justify-content: space-between; align-items: center">
        <div style="font-size: 16px; font-weight: bold">
          <span>🎯 我的目标</span>
        </div>
        <el-button type="primary" :icon="Plus" @click="handleCreate">添加目标</el-button>
      </div>
    </template>

    <el-table :data="tableData" v-loading="loading" style="width: 100%">
      <el-table-column prop="title" label="目标" min-width="180" show-overflow-tooltip />
      <el-table-column label="类型" width="110">
        <template #default="{ row }">{{ typeText[row.type] || row.type }}</template>
      </el-table-column>
      <el-table-column label="期望值" width="140">
        <template #default="{ row }">{{ row.target_value || '—' }}</template>
      </el-table-column>
      <el-table-column label="截止时间" width="130">
        <template #default="{ row }">{{ row.deadline || '—' }}</template>
      </el-table-column>
      <el-table-column label="状态" width="110">
        <template #default="{ row }">
          <el-tag
            :type="statusTagType[row.status]"
            style="cursor: pointer"
            @click="handleToggleStatus(row)"
          >
            {{ statusText[row.status] }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="150" fixed="right">
        <template #default="{ row }">
          <el-button link type="primary" @click="handleEdit(row)">修改</el-button>
          <el-button link type="danger" @click="handleDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-empty v-if="!loading && tableData.length === 0" description="还没有目标，先添加一个吧" />

    <div v-if="total > pageSize" style="margin-top: 16px; text-align: right">
      <el-pagination
        background
        layout="total, prev, pager, next"
        :total="total"
        :current-page="page"
        :page-size="pageSize"
        @current-change="handlePageChange"
      />
    </div>
  </el-card>

  <el-dialog v-model="dialogVisible" :title="form.id ? '修改目标' : '添加目标'" width="520">
    <el-form ref="formRef" :model="form" :rules="rules" label-position="top">
      <el-form-item label="目标标题" prop="title">
        <el-input v-model="form.title" placeholder="如：期末高数考90分" maxlength="100" show-word-limit />
      </el-form-item>

      <el-form-item label="类型" prop="type">
        <el-select v-model="form.type" style="width: 100%">
          <el-option label="📚 学习" value="study" />
          <el-option label="🏋️ 健身" value="fitness" />
          <el-option label="🍜 饮食" value="diet" />
          <el-option label="✨ 其他" value="other" />
        </el-select>
      </el-form-item>

      <el-form-item label="期望值" prop="target_value">
        <el-input v-model="form.target_value" placeholder="如：90分 / 减脂3kg" maxlength="100" />
      </el-form-item>

      <el-form-item label="截止时间" prop="deadline">
        <el-input v-model="form.deadline" placeholder="如：期末前 / 一个月后" maxlength="30" />
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="dialogVisible = false">取消</el-button>
      <el-button type="primary" :loading="submitting" @click="handleSubmit">保存</el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import { getGoalList, createGoal, updateGoal, deleteGoal } from '@/api/goal'

const loading = ref(false)
const submitting = ref(false)
const tableData = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(10)
const dialogVisible = ref(false)
const formRef = ref(null)

const typeText = {
  study: '📚 学习',
  fitness: '🏋️ 健身',
  diet: '🍜 饮食',
  other: '✨ 其他'
}

const statusText = {
  0: '已放弃',
  1: '进行中',
  2: '已完成'
}

const statusTagType = {
  0: 'info',
  1: 'warning',
  2: 'success'
}

const form = reactive({
  id: null,
  title: '',
  type: 'study',
  target_value: '',
  deadline: ''
})

const rules = {
  title: [{ required: true, message: '请输入目标标题', trigger: 'blur' }]
}

function resetForm() {
  Object.assign(form, { id: null, title: '', type: 'study', target_value: '', deadline: '' })
}

const load = async () => {
  loading.value = true
  try {
    const res = await getGoalList({ page: page.value, page_size: pageSize.value })
    if (res.code === 200) {
      // goals 接口返回的是数组（list_goals 不分页），兼容两种结构
      const data = res.data
      if (Array.isArray(data)) {
        tableData.value = data
        total.value = data.length
      } else {
        tableData.value = data?.items || []
        total.value = data?.total || 0
      }
    } else {
      ElMessage.error(res.message || '加载失败')
    }
  } catch (e) {
    ElMessage.error('网络异常，请稍后重试')
  } finally {
    loading.value = false
  }
}

function handleCreate() {
  resetForm()
  formRef.value?.clearValidate()
  dialogVisible.value = true
}

function handleEdit(row) {
  Object.assign(form, {
    id: row.id,
    title: row.title,
    type: row.type,
    target_value: row.target_value || '',
    deadline: row.deadline || ''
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
      title: form.title,
      type: form.type,
      target_value: form.target_value || null,
      deadline: form.deadline || null
    }
    const res = form.id ? await updateGoal(form.id, data) : await createGoal(data)
    if (res.code === 200) {
      ElMessage.success(form.id ? '更新成功' : '创建成功')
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

async function handleToggleStatus(row) {
  // 1进行中 -> 2已完成；2已完成 -> 1进行中；0已放弃 -> 1进行中
  const newStatus = row.status === 1 ? 2 : 1
  try {
    const res = await updateGoal(row.id, { status: newStatus })
    if (res.code === 200) {
      ElMessage.success('状态已更新')
      load()
    } else {
      ElMessage.error(res.message || '操作失败')
    }
  } catch (e) {
    ElMessage.error('网络异常，请稍后重试')
  }
}

async function handleDelete(row) {
  try {
    await ElMessageBox.confirm(`确认删除目标「${row.title}」？`, '提示', { type: 'warning' })
  } catch {
    return
  }
  try {
    const res = await deleteGoal(row.id)
    if (res.code === 200) {
      ElMessage.success('删除成功')
      load()
    } else {
      ElMessage.error(res.message || '删除失败')
    }
  } catch (e) {
    ElMessage.error('网络异常，请稍后重试')
  }
}

function handlePageChange(p) {
  page.value = p
  load()
}

onMounted(() => load())
</script>

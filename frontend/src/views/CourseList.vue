<template>
  <el-card style="max-width: 960px">
    <template #header>
      <div style="font-size: 16px; font-weight: bold">
        <span>课程管理</span>
      </div>
    </template>

    <div style="margin-bottom: 10px">
      <el-input
        placeholder="请输入名称或编码查询"
        v-model="params.keywords"
        clearable
        style="width: 240px; margin-right: 10px"
        @keyup.enter="handleSearch"
        @clear="handleSearch"
      />
      <el-button type="primary" :icon="Search" @click="handleSearch">查询</el-button>
      <el-button @click="handleReset">重置</el-button>
      <el-button type="success" :icon="Plus" @click="handleCreate">新增</el-button>
    </div>

    <el-table :data="tableData" v-loading="loading" style="width: 100%">
      <el-table-column prop="name" label="课程名称" width="160" />
      <el-table-column prop="code" label="课程编码" width="120" />
      <el-table-column prop="description" label="简介" show-overflow-tooltip />
      <el-table-column label="状态" width="90">
        <template #default="{ row }">
          <el-tag :type="row.status === 1 ? 'success' : 'danger'">
            {{ row.status === 1 ? '正常' : '停用' }}
          </el-tag>
        </template>
      </el-table-column>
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

  <el-dialog v-model="dialogVisible" :title="form.id ? '编辑课程' : '新增课程'" width="480">
    <el-form ref="formRef" :model="form" :rules="rules" label-width="80px">
      <el-form-item label="课程名称" prop="name">
        <el-input v-model="form.name" placeholder="请输入课程名称" clearable />
      </el-form-item>
      <el-form-item label="课程编码" prop="code">
        <el-input
          v-model="form.code"
          :disabled="!!form.id"
          placeholder="请输入课程编码"
          clearable
        />
      </el-form-item>
      <el-form-item label="课程简介" prop="description">
        <el-input
          type="textarea"
          v-model="form.description"
          placeholder="请输入课程简介"
          :rows="3"
        />
      </el-form-item>
      <el-form-item label="状态" prop="status">
        <el-radio-group v-model="form.status">
          <el-radio :value="1">正常</el-radio>
          <el-radio :value="0">停用</el-radio>
        </el-radio-group>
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
import { createCourse, deleteCourse, getCoursePageList, updateCourse } from '@/api/course'

const params = reactive({ page: 1, pageSize: 10, keywords: '' })
const loading = ref(false)
const submitting = ref(false)
const tableData = ref([])
const total = ref(0)
const dialogVisible = ref(false)
const formRef = ref(null)

const form = reactive({
  id: null,
  name: '',
  code: '',
  description: '',
  status: 1
})

const rules = {
  name: [{ required: true, message: '请输入课程名称', trigger: 'blur' }],
  code: [{ required: true, message: '请输入课程编码', trigger: 'blur' }]
}

function resetForm() {
  Object.assign(form, { id: null, name: '', code: '', description: '', status: 1 })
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
    name: row.name,
    code: row.code,
    description: row.description,
    status: row.status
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
      name: form.name,
      code: form.code,
      description: form.description,
      status: form.status
    }
    const res = form.id ? await updateCourse(form.id, data) : await createCourse(data)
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
    await ElMessageBox.confirm(`确认删除课程「${row.name}」？`, '提示', { type: 'warning' })
  } catch {
    return
  }
  try {
    const res = await deleteCourse(row.id)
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
    const res = await getCoursePageList({
      page: params.page,
      page_size: params.pageSize,
      keywords: params.keywords
    })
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
  params.keywords = ''
  params.page = 1
  load()
}

const handlePageChange = (page) => {
  params.page = page
  load()
}

onMounted(() => load())
</script>

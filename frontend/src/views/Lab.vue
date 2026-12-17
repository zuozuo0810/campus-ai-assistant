<template>
  <el-card style="max-width: 960px">
    <template #header>
      <div style="font-size: 16px; font-weight: bold">
        <span>健身房管理</span>
      </div>
    </template>

    <div style="margin-bottom: 10px">
      <el-input
        placeholder="请输入名称或描述查询"
        v-model="params.keywords"
        clearable
        style="width: 240px; margin-right: 10px"
        @keyup.enter="handleSearch"
      />
      <el-button type="primary" :icon="Search" @click="handleSearch">查询</el-button>
      <el-button @click="handleReset">重置</el-button>
      <el-button type="success" :icon="Plus" @click="handleCreate" v-if="userInfo.role === 'admin'"
        >新增</el-button
      >
    </div>

    <el-table :data="tableData" v-loading="loading" style="width: 100%">
      <el-table-column label="图片" width="80">
        <template #default="{ row }">
          <el-avatar :size="40" :src="row.img">
            {{ row.name?.charAt(0) }}
          </el-avatar>
        </template>
      </el-table-column>
      <el-table-column prop="name" label="名称" width="140" />
      <el-table-column prop="description" label="简介" show-overflow-tooltip />
      <el-table-column prop="location" label="位置" show-overflow-tooltip />
      <el-table-column prop="capacity" label="容量" width="80" />
      <el-table-column label="开放时间" width="160">
        <template #default="{ row }"> {{ row.open_time }} - {{ row.close_time }} </template>
      </el-table-column>
      <el-table-column label="状态" width="90">
        <template #default="{ row }">
          <el-tag :type="row.status === 1 ? 'success' : 'danger'">
            {{ row.status === 1 ? '启用' : '停用' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="150" fixed="right" v-if="userInfo.role === 'admin'">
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

  <el-dialog v-model="dialogVisible" :title="form.id ? '编辑健身房' : '新增健身房'" width="480">
    <el-form ref="formRef" :model="form" :rules="rules" label-width="80px">
      <el-form-item label="图片" prop="img">
        <el-upload
          class="avatar-uploader"
          :show-file-list="false"
          :http-request="uploadAvatar"
          accept=".jpg,.jpeg,.png,.gif,.webp"
          :before-upload="beforeAvatarUpload"
        >
          <img v-if="imageUrl" :src="imageUrl" class="avatar" />
          <el-icon v-else class="avatar-uploader-icon"><Plus /></el-icon>
        </el-upload>
      </el-form-item>

      <el-form-item label="名称" prop="name">
        <el-input v-model="form.name" :disabled="!!form.id" placeholder="请输入健身房名称" />
      </el-form-item>

      <el-form-item label="简介" prop="description">
        <el-input type="textarea" v-model="form.description" placeholder="请输入简介" />
      </el-form-item>

      <el-form-item label="位置" prop="location">
        <el-input v-model="form.location" placeholder="请输入位置" clearable />
      </el-form-item>

      <el-form-item label="开放时间">
        <el-time-picker
          v-model="form.open_time"
          format="HH:mm"
          value-format="HH:mm"
          placeholder="开始时间"
          style="width: 140px; margin-right: 10px"
        />
        <el-time-picker
          v-model="form.close_time"
          format="HH:mm"
          value-format="HH:mm"
          placeholder="结束时间"
          style="width: 140px"
        />
      </el-form-item>

      <el-form-item label="容量" prop="capacity">
        <el-input-number v-model="form.capacity" :min="0" placeholder="请输入容量" />
      </el-form-item>

      <el-form-item label="状态" prop="status">
        <el-radio-group v-model="form.status">
          <el-radio :value="1">启用</el-radio>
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
import { ref, reactive, watch, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Plus } from '@element-plus/icons-vue'
import { createLab, deleteLab, getLabPageList, updateLab } from '@/api/lab'
import { uploadFileApi } from '@/api/file'
import { useUser } from '@/utils/user'

const { userInfo } = useUser()

const params = reactive({
  page: 1,
  pageSize: 10,
  keywords: ''
})

const loading = ref(false)
const submitting = ref(false)
const tableData = ref([])
const total = ref(0)
const dialogVisible = ref(false)
const formRef = ref(null)
const imageUrl = ref('')

const form = reactive({
  id: null,
  name: '',
  description: '',
  img: '',
  location: '',
  capacity: 20,
  open_time: '08:00',
  close_time: '18:00',
  status: 1
})

const rules = {
  name: [{ required: true, message: '请输入健身房名称', trigger: 'blur' }]
}

function resetForm() {
  Object.assign(form, {
    id: null,
    name: '',
    description: '',
    img: '',
    location: '',
    capacity: 20,
    open_time: '08:00',
    close_time: '18:00',
    status: 1
  })
  imageUrl.value = ''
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
    description: row.description,
    location: row.location,
    capacity: row.capacity,
    open_time: row.open_time,
    close_time: row.close_time,
    img: row.img,
    status: row.status
  })
  imageUrl.value = row.img || ''
  formRef.value?.clearValidate()
  dialogVisible.value = true
}

watch(
  () => form.img,
  (val) => {
    imageUrl.value = val || ''
  }
)

function beforeAvatarUpload(rawFile) {
  const imageTypes = ['image/jpeg', 'image/png', 'image/gif', 'image/webp']
  if (!imageTypes.includes(rawFile.type)) {
    ElMessage.error('只能上传图片')
    return false
  }
  if (rawFile.size / 1024 / 1024 > 2) {
    ElMessage.error('上传图片大小不能超过 2MB')
    return false
  }
  return true
}

async function uploadAvatar(options) {
  try {
    const res = await uploadFileApi(options.file)
    if (res.code === 200) {
      form.img = res.data.url
    } else {
      ElMessage.error(res.message || '上传失败')
    }
  } catch (e) {
    ElMessage.error('上传失败，请稍后重试')
  }
}

async function handleSubmit() {
  if (!formRef.value) return
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return

  submitting.value = true
  try {
    if (form.id) {
      const res = await updateLab(form.id, {
        name: form.name,
        description: form.description,
        location: form.location,
        capacity: form.capacity,
        open_time: form.open_time,
        close_time: form.close_time,
        img: form.img,
        status: form.status
      })
      if (res.code === 200) {
        ElMessage.success('保存成功')
        dialogVisible.value = false
        load()
      } else {
        ElMessage.error(res.message || '保存失败')
      }
    } else {
      const res = await createLab({
        name: form.name,
        description: form.description,
        location: form.location,
        capacity: form.capacity,
        open_time: form.open_time,
        close_time: form.close_time,
        img: form.img,
        status: form.status
      })
      if (res.code === 200) {
        ElMessage.success('新增成功')
        dialogVisible.value = false
        load()
      } else {
        ElMessage.error(res.message || '新增失败')
      }
    }
  } catch (e) {
    ElMessage.error('网络异常，请稍后重试')
  } finally {
    submitting.value = false
  }
}

async function handleDelete(row) {
  try {
    await ElMessageBox.confirm(`确认删除健身房「${row.name}」？`, '提示', {
      type: 'warning'
    })
  } catch {
    return
  }

  try {
    const res = await deleteLab(row.id)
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
    const res = await getLabPageList({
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

<style scoped>
.avatar-uploader .avatar {
  width: 120px;
  height: 120px;
  display: block;
  object-fit: cover;
}
</style>

<style>
.avatar-uploader .el-upload {
  width: 120px;
  height: 120px;
  border: 1px dashed var(--el-border-color);
  border-radius: 6px;
  cursor: pointer;
  position: relative;
  overflow: hidden;
  transition: var(--el-transition-duration-fast);
}
.avatar-uploader .el-upload:hover {
  border-color: var(--el-color-primary);
}
.el-icon.avatar-uploader-icon {
  font-size: 28px;
  color: #8c939d;
  width: 120px;
  height: 120px;
  text-align: center;
}
</style>

<template>
  <el-card style="max-width: 960px">
    <template #header>
      <div style="font-size: 16px; font-weight: bold">
        <span>菜品管理</span>
      </div>
    </template>

    <div style="margin-bottom: 10px">
      <el-input
        placeholder="请输入名称或原料查询"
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
      <el-table-column label="图片" width="80">
        <template #default="{ row }">
          <el-avatar :size="40" :src="row.img" shape="square">
            {{ row.name?.charAt(0) }}
          </el-avatar>
        </template>
      </el-table-column>
      <el-table-column prop="name" label="菜品名称" width="140" />
      <el-table-column prop="canteen" label="所在食堂" width="120" />
      <el-table-column prop="stall" label="窗口" width="100" />
      <el-table-column prop="price" label="价格" width="80">
        <template #default="{ row }">¥{{ row.price }}</template>
      </el-table-column>
      <el-table-column prop="ingredients" label="原料" show-overflow-tooltip />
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

  <el-dialog v-model="dialogVisible" :title="form.id ? '编辑菜品' : '新增菜品'" width="500">
    <el-form ref="formRef" :model="form" :rules="rules" label-width="100px">
      <el-form-item label="图片" prop="img">
        <el-upload
          class="avatar-uploader"
          :show-file-list="false"
          :http-request="uploadImg"
          accept=".jpg,.jpeg,.png,.gif,.webp"
          :before-upload="beforeImgUpload"
        >
          <img v-if="imageUrl" :src="imageUrl" class="cuisine-img" />
          <el-icon v-else class="uploader-icon"><Plus /></el-icon>
        </el-upload>
      </el-form-item>

      <el-form-item label="菜品名称" prop="name">
        <el-input v-model="form.name" placeholder="请输入菜品名称" clearable />
      </el-form-item>

      <el-form-item label="所在食堂" prop="canteen">
        <el-input v-model="form.canteen" placeholder="如：第一食堂 1楼" clearable />
      </el-form-item>

      <el-form-item label="窗口" prop="stall">
        <el-input v-model="form.stall" placeholder="请输入窗口号" clearable />
      </el-form-item>

      <el-form-item label="价格" prop="price">
        <el-input-number v-model="form.price" :min="0" style="width: 100%" />
      </el-form-item>

      <el-form-item label="主要原料" prop="ingredients">
        <el-input v-model="form.ingredients" placeholder="请输入主要原料" clearable />
      </el-form-item>

      <el-form-item label="简介" prop="description">
        <el-input
          type="textarea"
          v-model="form.description"
          placeholder="请输入菜品简介"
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
import { ref, reactive, watch, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Plus } from '@element-plus/icons-vue'
import { createCuisine, deleteCuisine, getCuisinePageList, updateCuisine } from '@/api/cuisine'
import { uploadFileApi } from '@/api/file'

const params = reactive({ page: 1, pageSize: 10, keywords: '' })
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
  img: '',
  canteen: '',
  stall: '',
  price: 0,
  ingredients: '',
  description: '',
  status: 1
})

const rules = {
  name: [{ required: true, message: '请输入菜品名称', trigger: 'blur' }],
  canteen: [{ required: true, message: '请输入所在食堂', trigger: 'blur' }],
  stall: [{ required: true, message: '请输入窗口', trigger: 'blur' }],
  price: [{ required: true, message: '请输入价格', trigger: 'blur' }],
  ingredients: [{ required: true, message: '请输入主要原料', trigger: 'blur' }]
}

function resetForm() {
  Object.assign(form, {
    id: null,
    name: '',
    img: '',
    canteen: '',
    stall: '',
    price: 0,
    ingredients: '',
    description: '',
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
    img: row.img,
    canteen: row.canteen,
    stall: row.stall,
    price: row.price,
    ingredients: row.ingredients,
    description: row.description,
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

function beforeImgUpload(rawFile) {
  const imageTypes = ['image/jpeg', 'image/png', 'image/gif', 'image/webp']
  if (!imageTypes.includes(rawFile.type)) {
    ElMessage.error('只能上传图片')
    return false
  }
  if (rawFile.size / 1024 / 1024 > 2) {
    ElMessage.error('上传图片大小不能超过2M')
    return false
  }
  return true
}

async function uploadImg(options) {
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
    const data = {
      name: form.name,
      img: form.img || null,
      canteen: form.canteen,
      stall: form.stall,
      price: form.price,
      ingredients: form.ingredients,
      description: form.description || null,
      status: form.status
    }
    const res = form.id ? await updateCuisine(form.id, data) : await createCuisine(data)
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
    await ElMessageBox.confirm(`确认删除菜品「${row.name}」？`, '提示', { type: 'warning' })
  } catch {
    return
  }
  try {
    const res = await deleteCuisine(row.id)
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
    const res = await getCuisinePageList({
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
.cuisine-img {
  width: 80px;
  height: 80px;
  display: block;
  object-fit: cover;
  border-radius: 6px;
}
</style>

<style>
.avatar-uploader .el-upload {
  width: 80px;
  height: 80px;
  border: 1px dashed var(--el-border-color);
  border-radius: 6px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: var(--el-transition-duration-fast);
}
.avatar-uploader .el-upload:hover {
  border-color: var(--el-color-primary);
}
.uploader-icon {
  font-size: 28px;
  color: #8c939d;
}
</style>

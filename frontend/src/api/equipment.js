import request from '@/utils/request'

export function getEquipmentPageList(params) {
  return request({
    url: '/api/equipments/list',
    method: 'get',
    params
  })
}

export function createEquipment(data) {
  return request({
    url: '/api/equipments',
    method: 'post',
    data
  })
}

export function updateEquipment(id, data) {
  return request({
    url: `/api/equipments/${id}`,
    method: 'put',
    data
  })
}

export function deleteEquipment(id) {
  return request({
    url: `/api/equipments/${id}`,
    method: 'delete'
  })
}

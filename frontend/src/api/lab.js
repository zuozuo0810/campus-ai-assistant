import request from '@/utils/request'

export function getLabPageList(params) {
  return request({
    url: '/api/labs/list',
    method: 'get',
    params
  })
}

export function getLab(lab_id) {
  return request({
    url: `/api/labs/${lab_id}`,
    method: 'get'
  })
}

export function createLab(data) {
  return request({
    url: '/api/labs',
    method: 'post',
    data
  })
}

export function updateLab(id, data) {
  return request({
    url: `/api/labs/${id}`,
    method: 'put',
    data
  })
}

export function deleteLab(id) {
  return request({
    url: `/api/labs/${id}`,
    method: 'delete'
  })
}

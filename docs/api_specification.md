DEFAULT
Method	Endpoint	                                            Authorization	            Success
POST	/api/v1/auth/login	                                    Public	                    200
GET	    api/v1/auth/me	                                        Authenticated	            200
POST	/api/v1/auth/logout	                                    Authenticated	            200
GET	    /api/v1/students/me	                                    STUDENT	                    200
GET	    /api/v1/clearance/me	                                STUDENT	                    200
POST	/api/v1/admin/sync/registrar	                        ADMIN	                    200
GET	    /api/v1/admin/sync/registrar	                        ADMIN	                    200
GET	    /api/v1/admin/sync/registrar/{sync_id}/rejections   	ADMIN	                    200
GET	    /api/v1/admin/periods	                                ADMIN	                    200
POST	/api/v1/admin/periods	                                ADMIN	                    201
PATCH	/api/v1/admin/periods/{period_id}	                    ADMIN	                    200
GET	    /api/v1/admin/imports	                                ADMIN	                    200
GET	    /api/v1/admin/rejections	                            ADMIN	                    200
GET	    /api/v1/admin/audit	                                    ADMIN	                    200
GET	    /api/v1/deadlines/current	                            Authenticated	            200
GET	    /api/v1/staff/students	                                STAFF	                    200
GET	    /api/v1/staff/clearance/{student_id}	                STAFF	                    200
PATCH	/api/v1/staff/clearance/{student_id}	                STAFF	                    200
POST	/api/v1/staff/imports	                                Library/Accounting STAFF	201
GET	    /api/v1/reports/clearance/periods	                    ADMIN/Registrar STAFF	    200
GET	    /api/v1/reports/clearance	                            ADMIN/Registrar STAFF	    200
POST	/api/v1/slips	                                        STUDENT	                    201
POST	/api/v1/slips/verify	                                STAFF/ADMIN	                200
GET	    /	                                                    Public	                    200
GET	    /health	                                                Public	                    200

Required and optional query parameters
Endpoint	                                        Parameter	                Required	Default
/api/v1/clearance/me	                            period_id	                Yes	        —
/api/v1/staff/clearance/{student_id}	            period_id	                Yes	        —
/api/v1/admin/sync/registrar/{sync_id}/rejections	limit, offset	            No	        100, 0
/api/v1/admin/imports	                            limit, offset	            No	        100, 0
/api/v1/admin/rejections	                        limit, offset	            No	        100, 0
/api/v1/admin/audit	                                limit, offset	            No	        100, 0
/api/v1/reports/clearance	                        period_id               	Yes	        —

/api/v1/staff/imports                               period_id, file,manifest    Yes         


### Clearance Slip Validity

A signed clearance slip remains valid only when:

- Its digital signature is valid.
- The slip exists in the database.
- The slip has not expired.
- The slip has not been explicitly revoked.
- The student's current clearance status is CLEARED across all required offices.

A HOLD temporarily invalidates the student's existing clearance slip. Once all outstanding obligations are resolved, the existing slip becomes valid again, provided it has not expired or been explicitly revoked.

Normal clearance updates do not modify the slip's revocation timestamp.

Explicitly revoked slips remain invalid regardless of subsequent clearance decisions.

Both manual and automated clearance decisions are recorded in their respective audit tables.